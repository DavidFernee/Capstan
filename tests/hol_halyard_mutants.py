#!/usr/bin/env python3
"""Breaks Halyard's decoders on purpose, one small change at a time: tools/hol_halyard_check.py must refuse each.

A reader that found nothing wrong with a decoder that can fail would prove nothing. Every change here
lets some file read or write outside, overflow, divide by zero, unpack more than was agreed or never
finish, or takes away a promise that others lean on. `python3 -I tests/hol_halyard_mutants.py`.
"""
import importlib.util
import multiprocessing
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, I, N, J, G, F = "lib/halyard/picture.cap", "lib/halyard/inflate.cap", "lib/halyard/png_read.cap", "lib/halyard/jpeg_read.cap", "lib/halyard/gif_read.cap", "lib/halyard/flac_read.cap"
K, W, M, R = "lib/halyard/pack.cap", "lib/halyard/png_write.cap", "lib/halyard/flac_write.cap", "lib/halyard/rebuild.cap"
V = "lib/halyard/jpeg_write.cap"
C, B9, H9, T9, G9, K9, S9, R9, W9 = ("lib/halyard/" + n + ".cap" for n in ("video", "vp9_bits", "vp9_head", "vp9_turn", "vp9_guess", "vp9_block", "vp9_smooth", "vp9_read", "webm_read"))
TO, BO, SO, DO, UO, NO, AO = ("lib/halyard/opus_" + n + ".cap" for n in ("tables", "bits", "shape", "bands", "share", "tones", "read"))
PB, FC = "lib/halyard/plain_bits.cap", "lib/halyard/film_colour.cap"
L9, Y9 = "lib/halyard/film.cap", "lib/halyard/pace.cap"
VR, VF, VS, XO = ("lib/halyard/" + n + ".cap" for n in ("voice_read", "voice_form", "voice_sound", "opus_mix"))
B1, H1, M1, N1, T1, G1, V1, K1, S1, E1, R1, I1, D1 = ("lib/halyard/av1_" + n + ".cap" for n in ("bits", "head", "motion", "numbers", "turn", "guess", "move", "block", "smooth", "mend", "restore", "grain", "read"))
DP, Q1 = "lib/halyard/deep.cap", "lib/halyard/av1_pairs.cap"
BREAKS = [
    ("an index one past the end of a list", P, "at >= list.len()", "at > list.len()"),
    ("an index below 0", P, "if (at < 0 || at >= table.len())", "if (at >= table.len())"),
    ("a copy from before the start", I, "if (n < 1 || far < 1 || far > out.len())", "if (n < 1 || far < 1)"),
    ("a copy from what is not written yet", I, "if (n < 1 || far < 1 || far > out.len())", "if (n < 1 || far > out.len())"),
    ("more unpacked than was agreed, by a copy", I, 'if (n > want - out.len()) { return "too_long"; }\n            ByteInt from', "ByteInt from"),
    ("more unpacked than was agreed, by one byte", I, "if (out.len() >= want)", "if (out.len() > want)"),
    ("more unpacked than was agreed, by a stored block", I, 'if (n > want - out.len()) { return "too_long"; }\n    ByteInt from', "ByteInt from"),
    ("a stored block that runs past the data", I, "if (from < 0 || n > b.end - from)", "if (from < 0)"),
    ("reading bits past the end", I, "b.count <= 48 && b.at < b.end", "b.count <= 48"),
    ("more bits held than a number has", I, "b.count <= 48 && b.at < b.end", "b.count <= 60 && b.at < b.end"),
    ("codes that fill more than there is", I, "if (room < 0 || room > 65536)", "if (room > 65536)"),
    ("unpacking that never ends", I, 'if (!halyard_spend(allowance, INFLATE_BLOCK_WORK)) { return inflate_error("too_much_work"); }', ""),
    ("too short a result let through", I, 'if (out.len() != want) { return inflate_error("too_short"); }', ""),
    ("an allowance that goes below 0", P, "if (units < 0 || units > a.work)", "if (units < 0)"),
    ("an allowance that a file can raise", P, "if (units < 0 || units > a.work)", "if (units > a.work)"),
    ("a size multiplied with no limit", P, "width <= PICTURE_MOST_PIXELS / height && ", ""),
    ("a division by a height of 0", P, "width > 0 && height > 0 &&", "width > 0 &&"),
    ("a chunk longer than the file", N, 'if (len > b.len() - at - 12) { return deadeye_no_picture("truncated"); }', ""),
    ("a header with no room for it", N, 'if (len != 13) { return deadeye_no_picture("bad_header"); }', ""),
    ("a palette entry that is not there", N, "if (r >= colours) { return false; }", ""),
    ("a palette entry one past the end", N, "if (r >= colours) { return false; }", "if (r > colours) { return false; }"),
    ("a pixel placed outside the picture", N, "if (to < 0 || to > rgba.len() - 4) { return false; }", ""),
    ("a row above the first", N, "if (y > 0) { b = out.at(begin + x - row); }", "b = out.at(begin + x - row);"),
    ("a pixel before the row", N, "if (x >= back) { a = out.at(begin + x - back); }", "a = out.at(begin + x - back);"),
    ("rows that run past what was unpacked", N, 'if (high * (1 + row) > raw.len() - at) { return deadeye_no_picture("too_short"); }', ""),
    ("a colour above 255", N, "if (near > 255) { return 255; }", ""),
    ("a sample past the end of its row", N, "if (row + n >= px.len()) { return 0; }", ""),
    ("a shift below 0", N, "if (lower < 0 || row", "if (row"),
    ("a depth no picture has", N, "if (!png_depth_allowed(kind, depth) || ", "if ("),
    ("a transparent colour too short to compare", N, "f.clear.len() >= 6", "f.clear.len() >= 2"),
    ("the same chunk for ever", N, "at = data + len + 4;", "at = data - 8;"),
    ("a picture of another size than it says", N, "halyard_zeros(f.width * f.height * 4)", "halyard_zeros(f.width * f.height * 3)"),
    ("a function that calls itself", P, "    return list[at];", "    return halyard_look(list, at);"),
    ("a call out of the decoder", N, "    f.kind = kind;", "    f.kind = kind;\n    println(\"x\");"),
    ("a promise nobody keeps", N, "//! gives 1 <= result, result <= 4\n", "//! gives 2 <= result, result <= 4\n"),
    ("a need nobody meets", I, "to <= 1000, to <= lengths.len()", "to <= 300, to <= lengths.len()"),
    ("bits read past the end of a photo", J, "b.count <= 48 && b.at < b.data.len()", "b.count <= 48"),
    ("a byte looked at past the end", J, "            if (b.at + 1 >= b.data.len()) { return; }\n", ""),
    ("more bits held than a number has", J, "b.count <= 48 && b.at", "b.count <= 56 && b.at"),
    ("bits taken that are not there", J, "    if (b.count < n) { b.ran_out = true; b.count = 0; return 0; }\n", ""),
    ("a code longer than the bits that are left", J, "    if (length > b.count) { b.ran_out = true; return -1; }\n", ""),
    ("more symbols than the file has", J, " || n > total - next)", ")"),
    ("a code's first number that grows for ever", J, " || first > 65536 - n", ""),
    ("a coefficient put before the store", J, "    if (at < 0 || at > store.len() - 2 || v <", "    if (at > store.len() - 2 || v <"),
    ("a coefficient put half outside the store", J, "    if (at < 0 || at > store.len() - 2 || v <", "    if (at < 0 || at > store.len() - 1 || v <"),
    ("a coefficient too large for two bytes", J, " || v > JPEG_MOST)", ")"),
    ("a level that adds up without end", J, '    if (level < JPEG_LEAST || level > JPEG_MOST) { return "bad_level"; }\n', ""),
    ("a part the picture has not got", J, "if (which < 0 || which >= f.parts.len())", "if (which < 0)"),
    ("a first part the picture has not got", J, "if (one < 0 || one >= f.parts.len())", "if (one < 0)"),
    ("a scan with fewer codes than parts", J, " || bands.len() != chosen.len()", ""),
    ("a part of no width", J, "if (part_across < 1 || part_across > 4", "if (part_across > 4"),
    ("a second header", J, '    if (f.parts.len() > 0) { return "bad_order"; }\n', ""),
    ("a store larger than can be", J, '            if (first > HALYARD_MOST_BYTES) { return "too_large"; }\n', ""),
    ("a header shorter than its parts", J, '    if (size != 6 + count * 3) { return "bad_header"; }\n', ""),
    ("a fifth table of divisors", J, "table > 3 || wide > 1 ||", "wide > 1 ||"),
    ("a table that runs past its end", J, " || end - from < long)", ")"),
    ("symbols that run past their end", J, " if (total > end - from - 17) { return \"bad_codes\"; }", ""),
    ("an Exif entry past the end", J, "    if (at + 2 > end) { return 0; }\n", ""),
    ("a sum of cosines with no limit", J, "    if (v > JPEG_MOST_WORKED) { return JPEG_MOST_WORKED; }\n", ""),
    ("an item its list may not hold", J, "ByteInt same = jpeg_kept(w.held[c] * 8);", "ByteInt same = w.held[c] * 8;"),
    ("an item put past the end of its list", J, "w.held[r * 8 + c] = same;", "w.held[r * 8 + c + 1] = same;"),
    ("a sample put outside the plane", J, "if (at + c < plane.len()) { ", "if (at + c <= plane.len()) { "),
    ("a sample above 255", J, "plane.set(at + c, halyard_clamp(w.held[r * 8 + c] + 128))", "plane.set(at + c, w.held[r * 8 + c] + 128)"),
    ("a dot turned out of the picture", J, "first += down * (f.height - 1)", "first += down * f.height"),
    ("a segment longer than the file", J, '            if (size > b.len() - data) { return "truncated"; }\n', ""),
    ("a segment with less than no length", J, '            if (size < 0) { return "bad_header"; }\n', ""),
    ("a scan that begins again at itself", J, "next = jpeg_next_marker(b, s.bits.at);", "next = at;"),
    ("a shift the format has not got", J, " || shift > 13 ", " "),
    ("a code changed after it is in the list", J, "{ codes[i] = code; }", "{ codes[i] = code; code.counts.push(1); }"),
    ("a string from before the first dot", G, "if (from < 0 || from >= out.len()", "if (from >= out.len()"),
    ("a string from what is not written yet", G, "if (from < 0 || from >= out.len() ||", "if (from < 0 ||"),
    ("a string longer than the picture", G, "                if (long > want - out.len()) { long = want - out.len(); }\n", ""),
    ("a code longer than twelve bits", G, " && width < 12) { width += 1; }", ") { width += 1; }"),
    ("a code more than there is room for", G, "if (before_long > 0 && next + clear + 2 < GIF_CODES)", "if (before_long > 0)"),
    ("codes that begin again for ever", G, "        count -= width;\n", ""),
    ("packed dots past the end", G, '            if (at >= b.len()) { return "truncated"; }\n', ""),
    ("a small block past the end", G, "if (long == 0 || long >= b.len() - to) { return out.freeze(); }", "if (long == 0) { return out.freeze(); }"),
    ("a run of blocks that stands still", G, "        to += 1 + long;\n    }\n    return to;", "        to += long - long;\n    }\n    return to;"),
    ("colours past the end of the file", G, '        if (many * 3 >= b.len() - from) { return deadeye_no_picture("truncated"); }\n', ""),
    ("a colour that is not there", G, 'if (colour >= many) { return deadeye_no_picture("bad_colour"); }', ""),
    ("a dot off the side of the screen", G, " && over < screen_wide)", ")"),
    ("a dot below the screen", G, " && down < screen_high", ""),
    ("dots of no bits", G, "if (least < 1 || least > 8)", "if (least > 8)"),
    ("music read past its end", F, "while (b.count <= 48 && b.at < b.data.len())", "while (b.count <= 48)"),
    ("music's bits taken that are not there", F, "    if (b.count < n) { b.ran_out = true; b.count = 0; return 0; }\n", ""),
    ("a run of zeros with no end", F, "        if (b.count < 1) { b.ran_out = true; return n; }\n", ""),
    ("a sample too large for its place", F, "    if (v < -limit || v >= limit) { return false; }\n", ""),
    ("a guess from before the channel's place", F, " || each < order) {", ") {"),
    ("a weight too large", F, '                if (weight < -16384 || weight > 16383) { return "bad_channel"; }\n', ""),
    ("a difference with no limit", F, "    if (u > 8589934591) { b.ran_out = true; return 0; }\n", ""),
    ("all of a sample's bits left out", F, '    if (wasted >= depth) { return "bad_channel"; }\n', ""),
    ("a frame longer than there is room for", F, "    if (n < 0 || n > 65535) { return 0; }\n", ""),
    ("a second channel that is not there", F, '        if (s.channels != 2) { return flac_stop(s, "bad_frame"); }\n', ""),
    ("a ninth channel", F, "channels = ((facts >>> 9) & 7) + 1;", "channels = ((facts >>> 9) & 7) + 2;"),
    ("a depth of more bits than fit", F, 'if (depth < 4 || depth > 24) { why = "unsupported_depth"; depth = 16; }', ""),
    ("notes that run past the end", F, "        if (size > b.len() - at - 4) { return -1; }\n", ""),
    ("the same frame for ever", F, "    if (after <= s.at || after > s.data.len())", "    if (after > s.data.len())"),
    ("a whole piece with no limit", F, " || out.len() > FLAC_MOST_BYTES)", ")"),
    ("a file part way through that anyone may change", F, "export opaque struct ShantyFlac", "export struct ShantyFlac"),
    ("a table read past its end", K, "if (at < 0 || at >= table.len() / 4) { return 0; }", "if (at < 0 || at > table.len() / 4) { return 0; }"),
    ("a table written before its start", K, "if (at < 0 || at >= table.len() / 4 || v < 0", "if (at >= table.len() / 4 || v < 0"),
    ("a match that runs past the end", K, "while (n < 258 && at + n < data.len() &&", "while (n < 258 &&"),
    ("four bytes read where there are fewer", K, "if (data.len() - at >= 4) {", "if (data.len() - at >= 3) {"),
    ("a match with what is yet to come", K, "if (before >= 0 && before < at &&", "if (before >= 0 &&"),
    ("a match that moves nothing on", K, "            at += same;\n", "            at += same - same;\n"),
    ("packing with no limit", K, "    if (b.out.len() > PACK_MOST) { b.full = true; return; }\n", ""),
    ("a code of too many bits", K, "if (length < 2 || length > 15) { return; }", "if (length < 2) { return; }"),
    ("a row above the first", W, "if (above >= 0) {\n                        b = ", "{\n                        b = "),
    ("a sample before the row", W, "if (x > 0) { a = rgba.at(at - 4); }", "a = rgba.at(at - 4);"),
    ("a picture whose bytes are not those of its size", W, "    if (p.rgba.len() != pixels * 4) { return none; }\n", ""),
    ("rows with no limit", W, "        if (out.len() > PNG_WRITE_MOST) { return out.freeze(); }\n", ""),
    ("a sound's sample past the end", M, "    if (p + width > samples.len()) { return 0; }\n", ""),
    ("music written with no limit", M, "    if (o.out.len() > FLAC_WRITE_MOST) { o.full = true; return; }\n", ""),
    ("frames with no limit", M, "    if (out.len() > FLAC_WRITE_MOST - body.len()) { return false; }\n", ""),
    ("a sound of no channels", M, "s.channels < 1 || ", ""),
    ("a sound that says it is longer than any", M, "total > 1073000000 || ", ""),
    ("a photograph written with no limit", V, "    if (o.out.len() > JPEG_WRITE_MOST) { o.full = true; return; }\n    ByteInt hold", "    ByteInt hold"),
    ("a run of zeros that never ends", V, "zeros -= 16; }", "zeros -= 0; }"),
    ("a divisor that is not a byte", V, "if (v < 1 || v > 255) { v = 1; o.full = true; }", ""),
    ("a code with more symbols of a length than a byte holds", V, "        if (n > 255) { n = 255; o.full = true; }\n", ""),
    ("a level kept in a place that is not there", V, "o.last[which] = level;", "o.last[which + 1] = level;"),
    ("a compared picture shorter than the other", R, "    if (a.len() != b.len()) { return false; }\n", ""),
    ("a note about items that the maker of a list left out", J, "    //! items held -1099511627776 <= item, item <= 1099511627776\n    List", "    List"),
    ("a film's sample past the end", C, "if (at < 0 || at >= b.len()) { return 0; }\n    return b.at(at);", "if (at < 0 || at > b.len()) { return 0; }\n    return b.at(at);"),
    ("a film's sample below 0", C, "if (at < 0 || at >= b.len()) { return 0; }", "if (at >= b.len()) { return 0; }"),
    ("a film's sample written past the end", C, "if (at < 0 || at >= b.len() || v < 0 || v > 255) { return; }", "if (at < 0 || v < 0 || v > 255) { return; }"),
    ("a film's sample that is not a byte", C, "|| v < 0 || v > 255) { return; }", "|| v < 0) { return; }"),
    ("a number of two bytes half past the end", C, "if (at < 0 || at >= b.len() / 2) { return 0; }", "if (at < 0 || at > b.len() / 2) { return 0; }"),
    ("bits of a film's header past the end", PB, "b.at < 8589934592 && place < b.data.len()", "b.at < 8589934592"),
    ("a film's data past the end", B9, "b.at < b.end && b.at < b.data.len()", "b.at < b.end"),
    ("more bits held than a number has, in a film", B9, "while (b.count <= 40)", "while (b.count <= 48)"),
    ("filling that never ends", B9, "        b.count += 8;\n", "        b.count += 0;\n"),
    ("a film's picture larger than any may be", H9, "    if (width > VP9_MOST_SIDE || height > VP9_MOST_SIDE) { return \"too_large\"; }\n", ""),
    ("a chance divided by nothing counted", H9, "if (all < 1) { video_set", "if (all < 0) { video_set"),
    ("an average of no samples", G9, "    if (n < 1) { return 128 << deep_more(w.deep); }\n", ""),
    ("motion scaled from a picture of no size", K9, "if (from < 0 || from > HALYARD_MOST_BYTES || step_x > 80 || step_y > 80", "if (from < 0 || from > HALYARD_MOST_BYTES || step_y > 80"),
    ("motion from as far as a file likes", K9, "    if (start_x > HALYARD_MOST_BYTES || ", "    if ("),
    ("a kind of block there is not", K9, "    if (size > 12) { return true; }\n", ""),
    ("smoothing more than there is", S9, "if (level < 1 || level > SMOOTH_MOST) { return; }", "if (level < 1) { return; }"),
    ("a film's room with no limit", R9, "    if (all > VP9_MOST_ROOM) { return \"too_large\"; }\n", ""),
    ("a tile longer than the data", R9, "if (size > end - at) { return \"truncated\"; }\n                stop", "stop"),
    ("a frame longer than its packet", R9, "        if (size > end - at) { return \"truncated\"; }\n        if (size > 0)", "        if (size > 0)"),
    ("a tile that begins past the picture", R9, "    if (at > squares) { return squares; }\n", ""),
    ("rows moved for ever", R9, "for (ByteInt i = high; i > 0; i -= 1)", "for (ByteInt i = high; i > 0; i -= 0)"),
    ("more bytes of a film kept than there is room for", W9, "    if (w.to + data.len() > WEBM_ROOM) { return false; }\n    ByteInt to", "    ByteInt to"),
    ("a part of a film longer than what holds it", W9, "        if (w.size > end - body) { return \"damaged\"; }\n        if (w.id == WEBM_TICK)", "        if (w.id == WEBM_TICK)"),
    ("a part of no length read for ever", W9, "        if (n < 1) { return \"damaged\"; }\n        ByteInt body = at + n;\n        if (w.size > end - body) { return \"damaged\"; }\n        ByteInt next = body + w.size;\n        if (w.id == WEBM_SEEK)", "        ByteInt body = at + n;\n        if (w.size > end - body) { return \"damaged\"; }\n        ByteInt next = body + w.size;\n        if (w.id == WEBM_SEEK)"),
    ("a part used before it has arrived", W9, "    if (size > w.to - w.from - head) { return webm_wait(w); }\n    ByteInt body", "    ByteInt body"),
    ("a unit of time with no limit", W9, "if (tick < 1 || tick > 1000000000) { return \"damaged\"; }", "if (tick < 1) { return \"damaged\"; }"),
    ("a time later than any", W9, "        if (ticks > WEBM_MOST_TICKS) { return webm_wrong(w, \"damaged\"); }\n", ""),
    ("a fraction moved too far", W9, "if (down < 0 || down > 60) { return 0; }", "if (down > 60) { return 0; }"),
    ("a film's index with no limit", W9, "    if (n > WEBM_INDEX) { return; }\n", ""),
    ("stepping over nothing for ever", W9, "        if (n < 1) { return webm_wait(w); }\n        webm_take(w, n);", "        webm_take(w, n);"),
    ("a film longer than any file", W9, "            if (at >= WEBM_FAR) { return webm_wrong(w, \"too_large\"); }\n", ""),
    ("a table of the sound read past its end", TO, "if (at < 0 || at >= t.len()) { return 0; }\n    ByteInt v", "if (at < 0 || at > t.len()) { return 0; }\n    ByteInt v"),
    ("a number of the sound read before the first", TO, "if (at < 0 || at >= x.len()) { return 0; }", "if (at >= x.len()) { return 0; }"),
    ("a number of the sound with no limit", TO, "    if (v > most) { return most; }\n    if (v < -most)", "    if (v < -most)"),
    ("a number of the sound put past the end", TO, "if (at < 0 || at >= x.len()) { return; }", "if (at < 0 || at > x.len()) { return; }"),
    ("sound data read past the end", BO, "b.at < b.end && b.at < b.data.len()", "b.at < b.end"),
    ("sound data read past the end, from behind", BO, "if (place < b.data.len()) { v = b.data.at(place); }", "v = b.data.at(place);"),
    ("sound data read before the beginning, from behind", BO, "if (b.back < b.end - b.from) {", "if (b.back <= b.end - b.from) {"),
    ("a range of nothing divided by", BO, "    if (part < 1) { return 0; }\n", ""),
    ("a count of bits with no limit", BO, "if (b.used < 1099511627768) { b.used += 8; }", "b.used += 8;"),
    ("a band divided by a sum of nothing", SO, "opus_between(1, 1099511627776, sum)", "opus_between(0, 1099511627776, sum)"),
    ("a shape made whole that is nothing", SO, "    if (size < 1) { return; }\n", ""),
    ("a shape's squares added past what a number holds", SO, "opus_make_whole(List<ByteInt> x, int at, int n, ByteInt gain) {", "opus_make_whole(List<ByteInt> x, int at, int n, ByteInt gain) {\n    n = n * 65536;"),
    ("pulses moved up without end", SO, "opus_between(0, 6, (entry >>> 3) - 1)", "((entry >>> 3) - 1)"),
    ("a band of no width", DO, "            if (n < 1 || n > 176) { return; }\n", ""),
    ("bits left over that pile up", DO, "spare = opus_between(-1099511627776, 1099511627776, spare + opus_get", "spare = (spare + opus_get"),
    ("bands asked for without end", UO, "                turn += 1;\n", ""),
    ("bits shared among no bands", UO, "opus_between(1, 100, wide));\n        ByteInt rest", "wide);\n        ByteInt rest"),
    ("a step in loudness that never ends", NO, "            turn += 1;\n", ""),
    ("a sound moved down too far", NO, "ByteInt down = opus_between(10, 62, 42 - (level >> 24));", "ByteInt down = 42 - (level >> 24);"),
    ("an echo from as far as a file likes", NO, "h.period = opus_between(0, 1022, (16 << octave) + opus_plain(b, 4 + octave) - 1);", "h.period = (16 << octave) + opus_plain(b, 4 + octave) - 1;"),
    ("a sound packet with no first byte", AO, "    if (data.len() < 1) { return \"truncated\"; }\n", ""),
    ("more moments of a sound than there is room for", AO, "    if (o.moments + n > OPUS_MOST_MOMENTS) { return; }\n", ""),
    ("a sound packet of no frames", AO, "if (frames < 1 || frames > 48)", "if (frames > 48)"),
    ("bytes to pass over that never end", AO, "            at += 1;\n            if (pad", "            if (pad"),
    ("a time in the sound with no limit", L9, "film.sound_next = video_between(-FILM_FAR, FILM_FAR, place + moments);", "film.sound_next = place * 64;"),
    ("a voice's pulse with no largest size", VR, "v = opus_between(0, 32767, 2 * v + opus_voice_answer(b, t, VOICE_SMALLER));", "v = 2 * v + opus_voice_answer(b, t, VOICE_SMALLER);"),
    ("a rough form of a voice that there is none of", VR, "f.rough = opus_between(0, 31, opus_voice_answer(b, t, VOICE_FORM + 64 * wide + voiced));", "f.rough = opus_voice_answer(b, t, VOICE_FORM + 64 * wide + voiced);"),
    ("a bend of the pitch that there is none of", VR, "f.bend = opus_between(0, 33, opus_voice_answer(b, t, from));", "f.bend = opus_voice_answer(b, t, from);"),
    ("a pitch that steps below 0", VR, "f.pitch = opus_between(0, 65535, f.pitch + step - 9);", "f.pitch = f.pitch + step - 9;"),
    ("a division by how far apart two places of a voice are", VF, "ByteInt below = opus_between(1, 256,", "ByteInt below = opus_between(0, 256,"),
    ("a division by how heavy a place of a voice is", VF, "return opus_between(1, 65536, y", "return opus_between(0, 65536, y"),
    ("a division by the largest number of a voice's filter", VF, "ByteInt by = opus_between(1, 1048576,", "ByteInt by = opus_between(0, 1048576,"),
    ("a voice's filter with nothing left of it", VF, "ByteInt left = opus_between(1, 1073741824,", "ByteInt left = opus_between(0, 1073741824,"),
    ("a shift below 0 in a voice's filter", VF, "opus_between(17, 31, opus_digits(left))", "opus_between(0, 31, opus_digits(left))"),
    ("a voice's filter that can run away", VF, "        if (last > 16773022 || last < -16773022) { return false; }\n", ""),
    ("places of a voice past the end of their table", VF, "row = 17; }", "row = 34; }"),
    ("a voice's filter that lets a sum grow", VS, "return opus_between(-1099511627776, 1099511627776, sum >> 12);", "return sum;"),
    ("noise in a voice that grows for ever", VS, "s.noise = (s.noise + raw) & 4294967295;", "s.noise = s.noise + raw;"),
    ("a voice louder than there is a number for", VS, "s.loud = opus_between(0, 63, v);", "s.loud = v;"),
    ("a voice longer than its frame", VS, "    if (o.filled + long <= 2880) {", "    if (long <= 2880) {"),
    ("a pitch that goes back further than is remembered", VS, "return 16 + opus_small(opus_between(0, 272, opus_between(least, 9 * least, back) - 16), 272);", "return 16 + opus_small(opus_between(0, 63000, back), 63000);"),
    ("a voice with a list too short for its moments", VS, "given: opus_zeros(688)", "given: opus_zeros(680)"),
    ("a voice at a rate that there is none of", XO, "rate = kind / 4;", "rate = kind;"),
    ("a voice in a frame of one byte", XO, "    if (n < 2) { n = 0; }\n", ""),
    ("a bridge longer than its frame", XO, "ByteInt extra = opus_between(0, bytes, found >>> 1);", "ByteInt extra = found >>> 1;"),
    ("a bridge with a list too short for its moments", XO, "bridge: opus_zeros(480)", "bridge: opus_zeros(240)"),
    ("a frame longer than there is room for", XO, "return 960 * pieces;", "return 1920 * pieces;"),
    ("a frame shortened to end before the data", BO, "b.end = opus_between(0, 1073741824, b.end - n);", "b.end = b.end - n;"),
    ("three samples at once with a sum too large for a number", G9, "const int THREE_HALVES = 288301019841167424;", "const int THREE_HALVES = 9223372036854775807;"),
    ("a row of threes past the end of their list", G9, "int row = i * 22;", "int row = i * 23;"),
    ("a list too short for the threes", G9, "threes: three_room(1584)", "threes: three_room(1500)"),
    ("three samples of which one is more than a byte", G9, "return (low | (over * 255)) & (((v >>> 19) & THREE_ONES) * 255);", "return low | (over * 255);"),
    ("three samples of ten bits at once with a sum too large for a number", G9, "const int THREE_TEN_HALVES = 540502839492313152;", "const int THREE_TEN_HALVES = 9223372036854775807;"),
    ("three samples of which one is more than ten bits", G9, "return (low | (over * 1023)) & (((v >>> 19) & THREE_ONES) * 1023);", "return low | (over * 1023);"),
    ("ten bits, and a weight as large as a file likes", G9, "        return;\n    }\n    ByteInt ta = ((t.a + 16) & 31) - 16;", "        return;\n    }\n    ByteInt ta = t.a * HALYARD_MOST_BYTES;"),
    ("a row of threes of ten bits past the end of their list", G9, "for (int j = 0; j < 22 && j * 3 < wide; j += 1) { threes[row + j] = deep_three", "for (int j = 0; j < 23 && j * 3 < wide; j += 1) { threes[row + j] = deep_three"),
    ("the upper half of a film's number as large as a file likes", T9, "video_between(-2, 1, video_signed(coefficients, DEEP_TOPS + i * wide + j))", "video_signed(coefficients, DEEP_TOPS + i * wide + j)"),
    ("a film's numbers kept in more bits than there are", T9, "const int TURN_HALF_DEEP = 524288;", "const int TURN_HALF_DEEP = 1048576;"),
    ("a column of a film's block longer than its list", T9, "for (int i = 0; i < 32 && i < wide; i += 1) { x.t[i] = same; }", "for (int i = 0; i < 33 && i < wide + 1; i += 1) { x.t[i] = same; }"),
    ("a row of colours further than a number goes", FC, "0 <= line, line <= 1099511627776, 0 <= colour", "0 <= colour"),
    ("a dot written past the end", FC, "at > out.len() - 4", "at > out.len()"),
    ("a second row further than a number goes", FC, "0 <= wide, wide <= 16384, 0 <= colour", "0 <= colour"),
    ("a picture that is shown for no time", Y9, "video_between(1000, 10000000, shown)", "video_between(0, 10000000, shown)"),
    ("a time too long to multiply", Y9, "video_between(0, 10000000, took) * PACE_ALL", "took * PACE_ALL"),
    ("a wait that doubles for ever", Y9, "video_between(PACE_LATER, PACE_LATEST, pace.wait * 2)", "pace.wait * 2"),
    ("a smaller size than there is", Y9, " && pace.down < pace.sizes", ""),
    ("an AV1 repair divided by 0", R1, "/ (z + 1)", "/ (z - 200)"),
    ("AV1 numbers read past the end of a piece", B1, "if (b.at < b.end && b.at < b.data.len())", "if (b.at < b.end)"),
    ("AV1 chances looked for past the table", B1, "if (at < 0 || at + n >= t.len() / 2) { return 0; }", "if (at < 0) { return 0; }"),
    ("an AV1 answer that takes nothing off the range", B1, "    if (low >= high || high > 65535) { low = 0; high = b.range; }      // never so for chances that go down\n", ""),
    ("an AV1 range split outside itself", B1, "    if (low >= range) { return range - 1; }\n", ""),
    ("an AV1 setting that is not there", H1, "if (at < 0 || at >= list.len()) { return 0; }", "if (at < 0) { return 0; }"),
    ("AV1 tile sizes shifted by less than nothing", H1, "if (least > 0) { area = area >>> (least + 1); }", "area = area >>> (least - 1);"),
    ("an AV1 motion divided by a span outside its table", M1, "video_between(-31, 31, want)", "want"),
    ("AV1 neighbours above the picture", M1, "if (t.row + down < 0 || t.col + across < 0) { return; }", ""),
    ("an AV1 number shifted too far by its place", N1, "return video_between(2, 5, av1_small(t, AV1_TX_WIDTH_LOG2 + size));", "return av1_small(t, AV1_TX_WIDTH_LOG2 + size);"),
    ("AV1 levels taken from more than there are", N1, "return video_at_most((sum + 1) >> 1, 4) + 26", "return ((sum + 1) >> 1) + 26"),
    ("an AV1 turn that grows without end", T1, "    if (v < -32768) { return -32768; }\n", ""),
    ("an AV1 filter that is not there", G1, "video_between(0, 4, fill)", "fill"),
    ("AV1 filters stronger than a sum has room for", V1, "video_between(-127, 127, video_signed(wide, AV1_WARPED_FILTERS + i * 2))", "video_signed(wide, AV1_WARPED_FILTERS + i * 2)"),
    ("an AV1 picture scaled out of all bounds", V1, "scale_y = video_between(1, 65536, (high * 16384 + height / 2) / height);", "scale_y = (high * 16384 + height / 2) / height;"),
    ("an AV1 bend without limits", V1, "video_between(-32768, 32767, bend[2] - 65536)", "bend[2] - 65536"),
    ("AV1 motion worked out from places too far apart", V1, "dx = video_between(-8448, 8448, dx);", ""),
    ("an AV1 block that is cut with no size left", K1, "if (size > 21) { t.broken = true; return; }", ""),
    ("an AV1 turn of a size there is not", K1, "video_at_most(av1_small(t, AV1_SPLIT_TX_SIZE + first), 18)", "av1_small(t, AV1_SPLIT_TX_SIZE + first)"),
    ("an AV1 block's height of 0", K1, "video_between(4, 64, av1_small(t, AV1_TX_HEIGHT + size))", "av1_small(t, AV1_TX_HEIGHT + size)"),
    ("an AV1 edge smoothed by more than there is", S1, "ByteInt level = video_between(0, 63, change + video_between(0, 63, x.h[AV1_H_SOFT + which]));", "ByteInt level = change + video_between(0, 63, x.h[AV1_H_SOFT + which]);"),
    ("an AV1 direction from sums with no bound", E1, "video_at_most(av1_apart(m.sums[which]), 32768)", "av1_apart(m.sums[which])"),
    ("an AV1 damping shifted by any amount", E1, "video_between(0, 63, x.h[AV1_H_CDEF_DAMPING] + more)", "x.h[AV1_H_CDEF_DAMPING] + more"),
    ("AV1 mending of a picture with no width", E1, "video_between(1, 16384, (video_between(1, 16384, t.x.h[AV1_H_WIDE]) + half) >> half)", "(t.x.h[AV1_H_WIDE] + half) >> half"),
    ("an AV1 repair with squares that grow", R1, "square = video_between(0, 67108863, square - m.squares[j]);", "square = square - m.squares[j];"),
    ("AV1 repairs past the last row", R1, "video_between(0, 32768, start + (64 >> half) - 1)", "start * 65536 * 65536"),
    ("AV1 grain leaning by a shift it has not", I1, "video_between(6, 9, x.h[AV1_H_GRAIN_LEAN_SHIFT])", "x.h[AV1_H_GRAIN_LEAN_SHIFT]"),
    ("AV1 grain between two points that are one", I1, "video_between(0, 131072, (65536 + (far >> 1)) / far)", "video_between(0, 131072, 65536 / (far - far))"),
    ("an AV1 grain level outside its table", I1, "ByteInt to = video_between(0, 255, x.h[points + 1 + i]);", "ByteInt to = x.h[points + 1 + i];"),
    ("a byte of AV1 past the end", D1, "if (at < 0 || at >= b.len()) { return 0; }", "if (at < 0) { return 0; }"),
    ("an AV1 picture larger than its room", D1, "ByteInt cells = video_at_most((t.stride >>> 2) * (t.high >>> 2), 16777216);", "ByteInt cells = t.stride * t.high * t.high * t.stride;"),
    ("an AV1 table of steps that is not there", D1, "video_between(0, 255, x.h[AV1_H_STEP])", "x.h[AV1_H_STEP]"),
    ("the same piece of AV1 for ever", D1, '    if (size < 0 || size > end - at) { return "truncated"; }\n', ""),
    ("a deep sample read past the end", DP, "if (at < 0 || at >= b.len() / 2) { return 0; }", "if (at < 0 || at >= b.len()) { return 0; }"),
    ("a deep sample read before the start", DP, "if (at < 0 || at >= b.len() / 2) { return 0; }", "if (at >= b.len() / 2) { return 0; }"),
    ("a deep sample too large for two bytes", DP, "at >= b.len() / 2 || v < 0 || v > 1023", "at >= b.len() / 2 || v < 0"),
    ("a deep sample written past the end", DP, "at >= b.len() / 2 || v < 0 || v > 1023", "v < 0 || v > 1023"),
    ("deep pairs of one row too many", Q1, "for (int i = 0; i < 135 && i < rows; i += 1)", "for (int i = 0; i < 136 && i <= rows; i += 1)"),
    ("deep pairs of one column too many", Q1, "for (int j = 0; j < 64 && j < cols; j += 1) {\n        ByteInt g", "for (int j = 0; j < 65 && j <= cols; j += 1) {\n        ByteInt g"),
    ("deep pairs taken from below the last row", Q1, "mid[at + 448]", "mid[at + 512]"),
    ("an AV1 rim read past its end", G1, "at >= rim.len()) { return 0; }\n    return rim[at];", "at > rim.len()) { return 0; }\n    return rim[at];"),
    ("an AV1 number of a deep picture with no bound", T1, "video_between(-2, 1, video_signed(from, DEEP_TOPS + at + j))", "video_signed(from, DEEP_TOPS + at + j)"),
    ("how much a deep picture varies, below 0", R1, "return video_between(0, 1073741824, ((square + 8) >> 4) * many - s * s);", "return ((square + 8) >> 4) * many - s * s;"),
]


spec = importlib.util.spec_from_file_location("check", os.path.join(ROOT, "tools/hol_halyard_check.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
texts = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in check.FILES}


def refuses(which):
    """(is this change refused, what to say of it)"""
    name, path, old, new = BREAKS[which]
    if old not in texts[path]:
        return False, f"FAIL {name}: the text to change is not there"
    try:
        # The function that was changed first: it is nearly always there that it shows.
        heads = [(m.start(), m.group(1)) for m in re.finditer(r"^(?:export )?(?:Tainted )?[\w<>]+\??\s(\w+)\(", texts[path], re.M)]
        at = texts[path].index(old)
        inside = [n for where, n in heads if where <= at][-1:]
        check.follow(list(dict(texts, **{path: texts[path].replace(old, new, 1)}).items()), inside)
    except check.Refused as e:
        return True, f"refused: {name}: {str(e).splitlines()[0]}"
    return False, f"FAIL {name}: accepted"


def main():
    sys.setrecursionlimit(20000)
    check.follow(list(texts.items()))       # whole, it is accepted
    missed = 0
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        said = pool.map(refuses, range(len(BREAKS)))
    for good, text in said:
        missed += not good
        if not good or "-v" in sys.argv:
            print(text)
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} broken decoders refused")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
