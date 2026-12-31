/// @file
/// Search public Lean archives for maximal contiguous passages under a bijective renaming.
/// Read jobs.txt and index cache/gln.tar.gz or, in --abc mode, cache/abc.tar.gz.
#include "lexer.hpp"

#include <archive.h>
#include <archive_entry.h>

#include <algorithm>
#include <clocale>
#include <ctime>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <utility>

using namespace std;
using lean::Token;
using lean::TokenId;
using lean::Vocabulary;

/// The GLN file containing the structure singled out by the attribution comment.
constexpr string_view focus = "GaussianModel/AbcAndZeta/Model/Adelic/Defs.lean";

/// Minimum run length in tokens for whole-file comparisons.
constexpr int context_width = 80;
/// Minimum length for nearly literal runs in the whole-release abc comparison.
constexpr int abc_width = 64;
/// Shorter threshold for the specifically attributed structure.
constexpr int structure_width = 24;

/// Test whether a token starts within the inclusive source lines of the structure.
bool in_structure(Token token) {
    return token.line >= 11 && token.line <= 20;
}

/// Select the target population, its size check and the applicable search scopes.
enum class Mode {
    /// AbcAndZeta, with both run thresholds and diagnostic spelling probes.
    standard,
    /// ForMathlib and Reciprocity, sharing the larger context index.
    other_roots,
    /// Downstream files outside AbcAndZeta and one local variant.
    outside,
    /// Index all of Sernau's abc files and search the four releases against them.
    abc
};

/// Parse the scanner mode before creating or truncating any output ledgers.
Mode parse_mode(int argc, char** argv) {
    if (argc == 1) {
        return Mode::standard;
    }
    if (argc == 2 && string_view(argv[1]) == "--other-roots") {
        return Mode::other_roots;
    }
    if (argc == 2 && string_view(argv[1]) == "--outside") {
        return Mode::outside;
    }
    if (argc == 2 && string_view(argv[1]) == "--abc") {
        return Mode::abc;
    }
    throw invalid_argument("Usage: scan [--other-roots | --outside | --abc]");
}

/// One source file with leading imports removed and physical line numbers retained.
struct Source {
    /// Member path in the original tar archive.
    string path;
    /// Token sequence used for all zero-based offsets in the run ledger.
    vector<Token> tokens;
};

/// One GLN window stored in the collision chain of its hash bucket.
struct Reference {
    /// Rolling hash of the normalized token window.
    uint64_t hash;
    /// Index of the GLN source in the target vector.
    int target;
    /// Zero-based GLN token offset after removing imports.
    int start;
    /// Previous reference in this bucket, or -1 at the end of the chain.
    int next;
};

/// Index every eligible start position for one fixed-length normalized window.
class Index {
    /// Multiplier for the polynomial hash, with unsigned wraparound.
    static constexpr uint64_t base = 0x9e3779b185ebca87ULL;
    /// Multiplier for subtracting the token leaving a full window.
    uint64_t power = 1;
    /// Head of each collision chain, with -1 for an empty bucket.
    vector<int> heads;

    /// Mix the rolling hash before selecting a power-of-two bucket.
    size_t bucket(uint64_t hash) const {
        hash = (hash ^ (hash >> 30)) * 0xbf58476d1ce4e5b9ULL;
        hash = (hash ^ (hash >> 27)) * 0x94d049bb133111ebULL;
        return (hash ^ (hash >> 31)) & (heads.size() - 1);
    }

public:
    /// Number of consecutive tokens required by this search scope.
    const int width;
    /// Candidate windows in insertion order, linked through Reference::next.
    vector<Reference> windows;

    /// Allocate the bucket table and precompute the outgoing token's weight.
    Index(int length, unsigned bits) : heads(1u << bits, -1), width(length) {
        for (int i = 0; i < width; ++i) {
            power *= base;
        }
    }

    /// Append a token to the hash, removing the oldest once the window is full.
    uint64_t advance(uint64_t hash, const Vocabulary& vocab, const vector<Token>& tokens,
                     int end) const {
        hash = hash * base + vocab.key(tokens[end]);
        if (end >= width) {
            hash -= vocab.key(tokens[end - width]) * power;
        }
        return hash;
    }

    /// Permit every context token but constrain the short scan to the attributed lines.
    bool accepts(Token token) const {
        return width != structure_width || in_structure(token);
    }

    /// Index a target in order, retaining only windows whose endpoints are in scope.
    void add(int target, const vector<Token>& tokens, const Vocabulary& vocab) {
        uint64_t hash = 0;
        for (int end = 0; end < int(tokens.size()); ++end) {
            hash = advance(hash, vocab, tokens, end);
            const int start = end + 1 - width;
            if (start < 0 || !accepts(tokens[start]) || !accepts(tokens[end])) {
                continue;
            }
            auto& head = heads[bucket(hash)];
            windows.push_back({hash, target, start, head});
            head = int(windows.size()) - 1;
        }
    }

    /// Return the most recently indexed candidate in a bucket, or -1 if it is empty.
    int first(uint64_t hash) const { return heads[bucket(hash)]; }
};

/// Scratch space for a one-to-one spelling map, reused across candidate windows.
class Bindings {
    /// Public token ID paired with each GLN spelling, or zero when unbound.
    vector<TokenId> forward;
    /// GLN token ID paired with each public spelling, or zero when unbound.
    vector<TokenId> reverse;

    /// Test a token pair against both directions of the current partial bijection.
    bool allows(Token a, Token b, const Vocabulary& vocab) const {
        return vocab.key(a) == vocab.key(b)
            && (!forward[a.id] || forward[a.id] == b.id)
            && (!reverse[b.id] || reverse[b.id] == a.id);
    }

public:
    /// Ensure the scratch arrays can address every token interned in this snapshot.
    void reserve(size_t size) {
        if (size > forward.size()) {
            forward.resize(size + 1024);
            reverse.resize(size + 1024);
        }
    }

    /// Extend right, then test the preceding pair with the full mapping still in place.
    /// Return zero if the run can extend left. Clear only the entries touched by this run.
    int maximal_length(const Index& index, const Vocabulary& vocab,
                       const vector<Token>& a, int x, const vector<Token>& b, int y) {
        const int limit = min(int(a.size()) - x, int(b.size()) - y);
        int size = 0;
        while (size < limit && index.accepts(a[x + size])
               && allows(a[x + size], b[y + size], vocab)) {
            forward[a[x + size].id] = b[y + size].id;
            reverse[b[y + size].id] = a[x + size].id;
            ++size;
        }
        const bool extends_left = x > 0 && y > 0 && index.accepts(a[x - 1])
            && allows(a[x - 1], b[y - 1], vocab);
        for (int i = 0; i < size; ++i) {
            forward[a[x + i].id] = 0;
            reverse[b[y + i].id] = 0;
        }
        return extends_left ? 0 : size;
    }
};

/// Per-archive accounting, including files with no eligible windows.
struct Snapshot {
    /// Snapshot identifier from the jobs ledger, or GLN or ABC for the index.
    string label;
    /// Number of regular Lean files seen.
    uint64_t files = 0;
    /// Sum of token counts after ignoring leading imports.
    uint64_t tokens = 0;
    /// Number of maximal runs emitted across both scopes.
    uint64_t runs = 0;
};

/// Resolve a regular Lean member's path, falling back to libarchive's native spelling.
string lean_path(archive_entry* entry) {
    if (archive_entry_filetype(entry) != AE_IFREG) {
        return {};
    }
    const char* name = archive_entry_pathname_utf8(entry);
    if (!name) {
        name = archive_entry_pathname(entry);
    }
    if (!name) {
        throw runtime_error("Archive member has no path");
    }
    return string_view(name).ends_with(".lean") ? name : "";
}

/// Read a complete tar member into memory without extracting it to the filesystem.
string contents(archive* input, archive_entry* entry, const string& name) {
    const auto size = archive_entry_size(entry);
    if (size < 0) {
        throw runtime_error("Invalid archive member size for " + name);
    }
    string raw(size, '\0');
    if (archive_read_data(input, raw.data(), raw.size()) != size) {
        throw runtime_error("Incomplete archive member " + name);
    }
    return raw;
}

/// Build one target index and compare it independently with each archive in the job list.
class Scanner {
    /// Vocabulary shared by the indexed targets and the current source archive.
    Vocabulary vocab;
    /// GLN paths and tokens, in tar member order.
    vector<Source> targets;
    /// Full-file windows for all indexed targets.
    Index context;
    /// Short windows restricted to the attributed structure.
    Index structure{structure_width, 10};
    /// Reusable two-way bindings for a candidate run.
    Bindings bindings;
    /// Diagnostic spellings in the same order as the published probe ledger.
    vector<pair<TokenId, string>> probes;
    /// Maximal aligned runs, with source and target coordinates.
    ofstream runs{"runs.tsv"};
    /// First occurrence of each probe in each public file.
    ofstream identifiers{"identifiers.tsv"};
    /// File, token and match totals per snapshot.
    ofstream counts{"counts.tsv"};
    /// Per-target token counts for coverage denominators.
    ofstream inventory{"targets.tsv"};

    /// Record one maximal match and its identifier, changed-token and literal-streak counts.
    void record(Snapshot& snapshot, const Source& source, int y, const Reference& ref,
                int length, const Index& index) {
        const auto& target = targets[ref.target];
        const auto& a = target.tokens;
        const auto& b = source.tokens;
        const int x = ref.start;
        int names = 0, changed = 0, longest = 0, streak = 0;
        for (int i = 0; i < length; ++i) {
            names += vocab.key(a[x + i]) == lean::identifier;
            if (a[x + i].id != b[y + i].id) {
                ++changed;
                streak = 0;
            } else {
                longest = max(longest, ++streak);
            }
        }
        if (index.width == abc_width && length < context_width && changed > 1) {
            return;
        }
        ++snapshot.runs;
        runs << snapshot.label << '\t' << source.path << '\t' << b[y].line << '\t'
             << b[y + length - 1].line << '\t' << y << '\t'
             << (index.width == structure_width ? "structure" : "context") << '\t'
             << target.path << '\t' << a[x].line << '\t' << a[x + length - 1].line << '\t'
             << x << '\t' << length << '\t' << names << '\t' << changed << '\t' << longest << '\n';
    }

    /// Verify every candidate against the actual tokens before accepting its hash hit.
    void inspect(const Index& index, Snapshot& snapshot, const Source& source) {
        const auto& tokens = source.tokens;
        uint64_t hash = 0;
        for (int end = 0; end < int(tokens.size()); ++end) {
            hash = index.advance(hash, vocab, tokens, end);
            const int start = end + 1 - index.width;
            if (start < 0) {
                continue;
            }
            for (int i = index.first(hash); i != -1; i = index.windows[i].next) {
                const auto& ref = index.windows[i];
                if (ref.hash != hash) {
                    continue;
                }
                const auto& target = targets[ref.target].tokens;
                const int length = bindings.maximal_length(index, vocab, target, ref.start,
                                                            tokens, start);
                if (length >= index.width) {
                    record(snapshot, source, start, ref, length, index);
                }
            }
        }
    }

    /// Add a target and count tokens eligible for the narrower GLN scan.
    void index_target(Source source) {
        const int id = int(targets.size());
        context.add(id, source.tokens, vocab);
        int eligible = 0;
        if (context.width != abc_width && source.path == focus) {
            structure.add(id, source.tokens, vocab);
            eligible = count_if(source.tokens.begin(), source.tokens.end(), in_structure);
        }
        inventory << source.path << '\t' << source.tokens.size() << '\t' << eligible << '\n';
        targets.push_back(std::move(source));
    }

    /// Emit only the first token occurrence per spelling, ignoring text inside comments.
    void find_probes(const Snapshot& snapshot, const Source& source, const string& raw) {
        for (const auto& [id, spelling] : probes) {
            if (raw.find(spelling) == string::npos) {
                continue;
            }
            for (Token token : source.tokens) {
                if (token.id == id) {
                    identifiers << snapshot.label << '\t' << source.path << '\t'
                                << token.line << '\t' << spelling << '\n';
                    break;
                }
            }
        }
    }

    /// Tokenize one Lean file, update its archive totals and index or search the resulting tokens.
    void process(Snapshot& snapshot, string name, const string& raw, bool indexing) {
        Source source{std::move(name), lean::Lexer(raw).tokens(vocab)};
        ++snapshot.files;
        snapshot.tokens += source.tokens.size();
        if (indexing) {
            index_target(std::move(source));
            return;
        }
        find_probes(snapshot, source, raw);
        bindings.reserve(vocab.size());
        if (!structure.windows.empty()) {
            inspect(structure, snapshot, source);
        }
        inspect(context, snapshot, source);
    }

    /// Visit regular Lean files in archive order and write a count row on successful completion.
    void run(const string& label, const string& path, bool indexing) {
        Snapshot snapshot{label};
        unique_ptr<archive, decltype(&archive_read_free)> input(archive_read_new(),
                                                                archive_read_free);
        if (!input) {
            throw runtime_error("Cannot allocate archive reader");
        }
        archive_read_support_filter_gzip(input.get());
        archive_read_support_format_tar(input.get());
        if (archive_read_open_filename(input.get(), path.c_str(), 1 << 18) != ARCHIVE_OK) {
            throw runtime_error("Cannot open archive " + path);
        }
        archive_entry* entry;
        int status;
        while ((status = archive_read_next_header(input.get(), &entry)) == ARCHIVE_OK
               || status == ARCHIVE_WARN) {
            const auto name = lean_path(entry);
            if (!name.empty()) {
                process(snapshot, name, contents(input.get(), entry, name), indexing);
            }
        }
        if (status != ARCHIVE_EOF) {
            throw runtime_error("Cannot finish reading " + path);
        }
        counts << label << '\t' << snapshot.files << '\t' << snapshot.tokens << '\t'
               << snapshot.runs << '\n';
        cerr << label << ' ' << snapshot.files << ' ' << snapshot.tokens << ' '
             << snapshot.runs << ' ' << clock() / double(CLOCKS_PER_SEC) << endl;
        for (auto* output : {&counts, &runs, &inventory, &identifiers}) {
            output->flush();
        }
    }

    /// Check that the chosen target archive matches the mode before scanning public files.
    void validate(Mode mode) const {
        if (mode == Mode::abc) {
            if (targets.size() != 2515 || !structure.windows.empty()) {
                throw runtime_error("Unexpected abc population in cache/abc.tar.gz");
            }
            return;
        }
        const size_t expected = mode == Mode::standard ? 341 : mode == Mode::outside ? 29 : 5783;
        const bool correct_scope = mode == Mode::standard
            ? structure.windows.size() > 50 : structure.windows.empty();
        if (targets.size() != expected || !correct_scope) {
            throw runtime_error("Unexpected GLN population for this mode in cache/gln.tar.gz");
        }
    }

public:
    /// Create the four result ledgers, index the target archive and initialize any probes.
    explicit Scanner(Mode mode)
        : context(mode == Mode::abc ? abc_width : context_width,
                  mode == Mode::other_roots || mode == Mode::abc ? 24 : 21) {
        for (auto* output : {&counts, &runs, &inventory, &identifiers}) {
            output->exceptions(ios::badbit | ios::failbit);
        }
        const bool abc = mode == Mode::abc;
        inventory << (abc ? "abc_path" : "gln_path") << "\ttokens\tstructure_tokens\n";
        counts << "snapshot\tfiles\ttokens\truns\n";
        identifiers << "snapshot\tpath\tfirst_line\tidentifier\n";
        runs << "snapshot\tpath\tfirst\tlast\tstart\tscope\t"
             << (abc ? "abc_path\tabc_first\tabc_last\tabc_start"
                     : "gln_path\tgln_first\tgln_last\tgln_start")
             << "\ttokens\tidentifiers\tchanged\tlongest_literal\n";
        run(abc ? "ABC" : "GLN", abc ? "cache/abc.tar.gz" : "cache/gln.tar.gz", true);
        validate(mode);
        if (mode == Mode::standard) {
            for (string spelling : {"AdelicModel", "GaussianModel", "lattice_step_mem_uIcc",
                                    "toGaussianModel", "GlobalLattices", "definableSubspaces",
                                    "IsVarianceNormalized", "SubspaceHeight", "deg_action"}) {
                probes.emplace_back(vocab.lookup(spelling), spelling);
            }
        }
    }

    /// Run one snapshot per line. Reset the dictionary so new names never leak across archives.
    void compare(istream& jobs) {
        const Vocabulary target_vocab = vocab;
        string line;
        while (getline(jobs, line)) {
            if (line.ends_with('\r')) {
                line.pop_back();
            }
            istringstream row(line);
            string label, path;
            if (!(row >> label)) {
                continue;
            }
            if (!getline(row >> ws, path) || path.empty()) {
                throw runtime_error("Missing archive path for " + label);
            }
            run(label, path, false);
            vocab = target_vocab;
        }
        if (jobs.bad()) {
            throw runtime_error("Cannot finish reading jobs.txt");
        }
    }
};

/// Run the selected scan and report any invalid inputs or incomplete ledger writes.
int main(int argc, char** argv) {
    try {
        setlocale(LC_ALL, ".UTF8");
        const auto mode = parse_mode(argc, argv);
        ifstream jobs("jobs.txt");
        if (!jobs) {
            throw runtime_error("Cannot open jobs.txt");
        }
        Scanner(mode).compare(jobs);
        return 0;
    } catch (const exception& error) {
        cerr << "scan: " << error.what() << '\n';
        return 1;
    }
}
