/** @file Draw the offline coverage bars and page through the five-way heading comparisons. */
"use strict";

/** Read a control or output region in the generated report by its unique ID. */
function element(id) {
    return document.getElementById(id);
}

/** Folder totals and declaration comparisons embedded by render.py, in ledger order. */
const evidence = JSON.parse(element("evidence").textContent);

/** Maximum number of heading comparisons shown on one page. */
const pageSize = 5;

/** Zero-based offset of the first visible comparison in the filtered list. */
let start = 0;

/** Append a styled child, treating any supplied source text as literal text. */
function append(parent, tag, text, className) {
    const child = document.createElement(tag);
    if (className) child.className = className;
    if (text != null) child.textContent = text;
    parent.append(child);
    return child;
}

/** Round a line estimate or result count and use consistent thousands separators. */
function count(value) {
    return Math.round(value).toLocaleString("en-US");
}

/** Keep tiny positive coverage estimates distinguishable from zero. */
function percentage(value) {
    if (value === 0) return "0%";
    if (value < 0.001) return "<0.001%";
    return value.toFixed(value < 1 ? 3 : 2) + "%";
}

/** Redraw each folder's matched line share for the selected release column. */
function draw() {
    const box = element("bars");
    const column = Number(element("release").value);
    box.replaceChildren();
    const header = append(box, "div", null, "bar");
    for (const title of ["GLN folder", "", "Share", "Lines"]) append(header, "span", title);
    for (const values of evidence.folders) {
        const row = append(box, "div", null, "bar");
        const lines = values[column];
        const share = 100 * lines / values[1];
        append(row, "span", values[0] === "ALL" ? "Whole release" : values[0]);
        const track = append(row, "span", null, "track");
        append(track, "span", null, "ink").style.width = share + "%";
        append(row, "span", percentage(share));
        append(row, "span", lines > 0 && lines < 0.5 ? "<1" : count(lines));
    }
}

/** Match a contrast and an optional spelling, module substring or exact article block ID. */
function matches(block, term, contrast) {
    if (contrast && block[8] !== contrast) return false;
    if (!term || block[7] === term) return true;
    for (const text of block.slice(0, 6)) {
        if (text.toLowerCase().includes(term)) return true;
    }
    return false;
}

/** Render one comparison, merging A and B if equal and linking GLN to the pinned source. */
function showBlock(block) {
    const item = append(element("hits"), "div", null, "item");
    const moduleName = block[5].replace("AlgebraicGeometry.Resolution.", "");
    append(item, "div", "Block " + block[7] + "  ·  " + moduleName + "  ·  line " + block[6], "meta");
    const terms = append(item, "div", null, "terms");
    const same = block[0] === block[1];
    const labels = [same ? "A and B" : "A · GRH", "B · embedded", "C · standalone", "D · AAC", "GLN"];
    for (const index of (same ? [0, 2, 3, 4] : [0, 1, 2, 3, 4])) {
        const term = append(terms, "div");
        append(term, "b", labels[index]);
        const name = append(term, index === 4 ? "a" : "span", block[index]);
        if (index === 4) {
            name.href = "https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/"
                + block[5].replaceAll(".", "/") + ".lean#L" + block[6];
        }
    }
}

/** Refresh the visible page, count and button states against both current filters. */
function search() {
    const term = element("q").value.trim().toLowerCase();
    const contrast = element("subset").value;
    const rows = [];
    for (const block of evidence.blocks) {
        if (matches(block, term, contrast)) rows.push(block);
    }
    const end = Math.min(start + pageSize, rows.length);
    element("prev").disabled = start === 0;
    element("next").disabled = end === rows.length;
    element("howmany").textContent = rows.length
        ? (start + 1) + "–" + end + " of " + count(rows.length)
        : "No matches";
    element("hits").replaceChildren();
    rows.slice(start, end).forEach(showBlock);
}

/** Return to the first page after either filter changes. */
function resetSearch() {
    start = 0;
    search();
}

/** Advance to the next set of matching headings. */
function nextPage() {
    start += pageSize;
    search();
}

/** Return to the preceding set of matching headings. */
function previousPage() {
    start -= pageSize;
    search();
}

element("release").onchange = draw;
element("subset").onchange = resetSearch;
element("q").oninput = resetSearch;
element("prev").onclick = previousPage;
element("next").onclick = nextPage;
draw();
resetSearch();
