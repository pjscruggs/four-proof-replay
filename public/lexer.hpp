/// @file
/// Lex Lean source for the four-proof public comparison, preserving original line numbers.
/// The scanner works on UTF-8 bytes and never evaluates a Lean command.
#pragma once

#include <cctype>
#include <cstdint>
#include <sstream>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <utility>
#include <vector>

/// Lexical rules shared by the GLN targets and each public snapshot.
namespace lean {

/// Index of a spelling in a vocabulary. Zero marks an unbound name in an alignment.
using TokenId = std::uint32_t;

/// All replaceable identifiers contribute this value to the rolling hash.
inline constexpr TokenId identifier = 1;

/// One token occurrence, before removing leading imports.
struct Token {
    /// Interned spelling, shared by the two sides of a comparison.
    TokenId id;
    /// One-based source line containing the first byte.
    std::uint32_t line;
};

/// Assign stable IDs to exact spellings and collapse only renameable words in search keys.
class Vocabulary {
    /// Spelling-to-ID map shared by the indexed targets and one comparison snapshot.
    std::unordered_map<std::string, TokenId> spellings;
    /// Hash contribution by ID. The first two indices are reserved for sentinel values.
    std::vector<TokenId> keys{0, identifier};

    /// Register space-separated Lean keywords and tactics as fixed spellings.
    void add(const std::string& words) {
        std::istringstream input(words);
        std::string word;
        while (input >> word) {
            intern(word, false);
        }
    }

public:
    /// Register the frozen vocabulary. names/sernau.py reads these same add calls.
    Vocabulary() {
        add("module public private protected noncomputable unsafe open scoped namespace section");
        add("end variable variables universe universes import expose set_option in where deriving");
        add("attribute true false with if then else match fun forall let rec do return for by");
        add("from show as at only using extends include omit mutual infix prefix postfix notation");
        add("syntax macro local abbrev Type Prop Sort _ sorry admit");
        add("rw rfl simp simpa exact refine apply intro intros have obtain rcases cases case");
        add("induction constructor left right calc omega linarith nlinarith ring ring_nf norm_num");
        add("exact_mod_cast push_cast norm_cast field_simp congr ext funext aesop trivial decide");
        add("native_decide assumption subst specialize replace convert change suffices clear");
        add("revert rename_i dsimp simp_all simp_rw unfold generalize use exists by_cases");
        add("by_contra contrapose contradiction positivity gcongr monotonicity filter_upwards");
        add("split split_ifs rcases rintro choose classical tauto grind first all_goals any_goals");
        add("repeat try skip exact? fin_cases interval_cases continuity fun_prop measurability");
        add("abel group apply_fun refine' apply_rules rwa nth_rw er wlog trans convert_to");
        add("constructor symm trace_state");
        add("theorem lemma def instance structure class inductive example axiom");
    }

    /// Intern a spelling once, retaining any classification assigned by the keyword list.
    TokenId intern(std::string spelling, bool renameable) {
        const auto [entry, inserted] = spellings.try_emplace(std::move(spelling), keys.size());
        if (inserted) {
            keys.push_back(renameable ? identifier : entry->second);
        }
        return entry->second;
    }

    /// Look up an expected keyword or probe, throwing if the target omitted it.
    TokenId lookup(const std::string& spelling) const { return spellings.at(spelling); }

    /// Return the spelling ID for fixed tokens or the shared identifier key.
    TokenId key(Token token) const { return keys[token.id]; }

    /// Return the array size needed for a direct lookup by any current token ID.
    std::size_t size() const { return keys.size(); }
};

/// Decode one code point at a byte offset, treating a truncated final byte as a single unit.
inline int decode(std::string_view source, std::size_t offset, std::size_t& width) {
    const unsigned char first = source[offset];
    width = first < 128 ? 1 : first < 224 ? 2 : first < 240 ? 3 : 4;
    if (width == 1 || offset + width > source.size()) {
        width = 1;
        return first;
    }
    int value = first & ((1 << (7 - width)) - 1);
    for (std::size_t i = 1; i < width; ++i) {
        value = (value << 6) | (source[offset + i] & 63);
    }
    return value;
}

/// Test the non-ASCII word ranges frozen for this scan, excluding multiplication and division.
inline bool unicode_word(int code) {
    return (code >= 192 && code < 0x2000 && code != 215 && code != 247)
        || (code >= 0x2070 && code < 0x20a0)
        || (code >= 0x2100 && code < 0x2150)
        || code >= 0x2c00;
}

/// Include apostrophes, underscores and digits in words, leaving qualified-name dots separate.
inline bool word(int code) {
    if (code < 128) {
        return std::isalnum(code) || code == '_' || code == '\'';
    }
    return unicode_word(code);
}

/// Read contiguous words, literals and symbols while tracking nested block comments.
class Lexer {
    /// Borrowed UTF-8 file contents.
    std::string_view source;
    /// Byte offset of the next unread character.
    std::size_t offset = 0;
    /// One-based physical line at the cursor.
    std::uint32_t line = 1;
    /// Number of unmatched block comment openers at the cursor.
    std::size_t depth = 0;

    /// Consume a comment delimiter, ignored byte or newline and report whether to skip it.
    bool skip() {
        const auto pair = source.substr(offset, 2);
        if (source[offset] == '\n') {
            ++line;
            ++offset;
        } else if (pair == "/-") {
            ++depth;
            offset += 2;
        } else if (depth && pair == "-/") {
            --depth;
            offset += 2;
        } else if (depth || std::isspace(static_cast<unsigned char>(source[offset]))) {
            ++offset;
        } else if (pair == "--") {
            offset = source.find('\n', offset);
        } else {
            return false;
        }
        return true;
    }

    /// Consume a string or guillemet-delimited identifier through its closing delimiter.
    void quoted(bool name) {
        while (offset < source.size()) {
            if (name && source.substr(offset, 2) == "»") {
                offset += 2;
                return;
            }
            const char current = source[offset++];
            if (!name && current == '\\' && offset < source.size()) {
                ++offset;
            } else if (current == '\n') {
                ++line;
            } else if (!name && current == '"') {
                return;
            }
        }
    }

    /// Consume one token and report whether its spelling is a candidate for renaming.
    bool consume() {
        std::size_t width;
        const int first = decode(source, offset, width);
        offset += width;
        if (first == '"' || first == 171) {
            quoted(first == 171);
            return first == 171;
        }
        if (!word(first)) {
            return false;
        }
        while (offset < source.size() && word(decode(source, offset, width))) {
            offset += width;
        }
        return first > 127 || !std::isdigit(first);
    }

public:
    /// Start a fresh lexical pass over a file that outlives this cursor.
    explicit Lexer(std::string_view bytes) : source(bytes) {}

    /// Intern non-comment tokens, then drop consecutive leading import lines as a unit.
    std::vector<Token> tokens(Vocabulary& vocabulary) {
        std::vector<Token> result;
        while (offset < source.size()) {
            if (skip()) {
                continue;
            }
            const auto start = offset;
            const auto first_line = line;
            const bool renameable = consume();
            const auto id = vocabulary.intern(std::string(source.substr(start, offset - start)),
                                              renameable);
            result.push_back({id, first_line});
        }
        const auto import_id = vocabulary.lookup("import");
        auto first = result.begin();
        while (first != result.end() && first->id == import_id) {
            const auto import_line = first->line;
            while (first != result.end() && first->line == import_line) {
                ++first;
            }
        }
        result.erase(result.begin(), first);
        return result;
    }
};

} // namespace lean
