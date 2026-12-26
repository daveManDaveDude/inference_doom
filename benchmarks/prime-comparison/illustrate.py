"""Create the illustrated article from the saved results. Needs ReportLab and Windows fonts."""
import argparse
import os
import sys
from pathlib import Path
from statistics import median

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import report as stats
sys.path.insert(0, str(stats.HERE.parent / "prime-four"))
import report4 as latest
from results4 import diagnostics
sys.path.pop(0)

W, H = A4
L, R = 43, W-43
WIDTH = R-L
INK, SUB, RULE = "#132D3B", "#455F69", "#CBD8D6"
SEA, DARK, LIGHT = "#00796E", "#00584F", "#E3F3EE"
GOLD, BLUE, SLATE, GRAY = "#BF501C", "#3A618F", "#667F8F", "#F2F6F6"
PAPER = "#FFFFFF"
ROOT = stats.HERE.parents[1]
URL = "https://github.com/PlummersSoftwareLLC/Primes/"
REF = "0bb2acaa5006a083af045c3f6462774bbd73387d"
REPO = URL + "tree/" + REF
RUST_SOURCE = URL + "blob/" + REF + "/PrimeRust/solution_8/cokieminer-sieve/src/"
FONT = {"s": "segoeui", "b": "segoeuib", "m": "seguisb", "h": "georgia",
        "hb": "georgiab", "i": "georgiai", "n": "consola", "nb": "consolab"}


def colour(value):
    return HexColor(value)


def measure(text, face, size):
    return pdfmetrics.stringWidth(text, face, size)


def box(x, y, w, h, col):
    c.setFillColor(colour(col))
    c.rect(x, H-y-h, w, h, fill=1, stroke=0)


def rule(x, y, u, v, col=RULE, thick=.65):
    c.setLineWidth(thick)
    c.setStrokeColor(colour(col))
    c.line(x, H-y, u, H-v)


def dot(x, y, r=2.6, col=SEA):
    c.setFillColor(colour(col))
    c.circle(x, H-y, r, fill=1, stroke=0)


def txt(x, y, text, size=11, face="s", col=INK, align="left", width=None):
    w = measure(text, face, size)
    if width is not None and w > width+.2:
        raise ValueError(f"Too wide ({w:.1f} > {width:.1f}) on {c.getPageNumber()}: {text}")
    dx = {"left": 0, "right": w, "centre": w/2}[align]
    if x-dx < 0 or x-dx+w > W or y > H:
        raise ValueError(text)
    c.setFillColor(colour(col))
    c.setFont(face, size)
    c.drawString(x-dx, H-y, text)
    return w


def paragraph(y, text, x=L, w=WIDTH, size=11.5, line=16.5, face="s", col=INK, stop=None):
    words = text.split()
    value = ""
    for word in words:
        trial = value + (" " if value else "") + word
        if measure(trial, face, size) > w:
            txt(x, y, value, size, face, col, width=w)
            y += line
            value = word
        else:
            value = trial
    if value:
        txt(x, y, value, size, face, col, width=w)
    if stop and y > stop+.1:
        raise ValueError(f"Page {c.getPageNumber()} exceeds {stop} at {y}: {text[:45]}")
    return y


def link(x, y, text, url, size=9.3):
    w = txt(x, y, text, size, "m", DARK)
    rule(x, y+1.6, x+w, y+1.6, SEA, .45)
    c.linkURL(url, (x, H-y-3, x+w, H-y+size), relative=0, thickness=0)
    return x+w+17


def small(y, text, x=L):
    txt(x, y, text, 9.3, "b", SEA)


def h2(y, text, x=L):
    txt(x, y, text, 16.5, "hb", INK, width=R-x)


def page(n, chapter, title, fontsize=28):
    c.setPageSize(A4)
    c.bookmarkPage(str(n))
    c.addOutlineEntry(title, str(n), level=0)
    # A compact eight-spoke mark echoes the eight wheel residues.
    cx, cy = L+8, 35
    for dx, dy in ((0, 8), (8, 0), (5.65, 5.65), (5.65, -5.65)):
        rule(cx-dx, cy-dy, cx+dx, cy+dy, SEA, 2.4)
    dot(cx, cy, 1.25, PAPER)
    txt(L+24, 39, "ASTRA", 11.3, "b")
    txt(L+76, 39, "SOFTWARE DRAG RACE", 9.1, "m", SUB)
    txt(R, 39, f"{n:02d}   /   {chapter.upper()}", 9.2, "b", SEA, "right")
    rule(L, 56, R, 56)
    txt(L, 100, title, fontsize, "h", INK, width=WIDTH)
    rule(L, 791, R, 791)
    txt(L, 810, "26 DEC 2026", 8.5, "b", SUB)
    txt(L+87, 810, "AMD RYZEN 7 8700F     /     LOCAL MEASUREMENTS", 8.5, "m", SUB)
    txt(R, 811, f"{n:02d}   /   15", 10, "nb", SEA, "right")


def table(y, headings, data, widths, row=25, highlight=(), size=10.7, head=9.2):
    widths = [x*WIDTH/sum(widths) for x in widths]
    allrows = [headings] + list(data)
    for i, values in enumerate(allrows):
        hot = i-1 in highlight and i > 0
        if i == 0:
            box(L, y, WIDTH, row, INK)
        elif hot:
            box(L, y, WIDTH, row, LIGHT)
        elif not i % 2:
            box(L, y, WIDTH, row, GRAY)
        x = L
        assert len(widths) == len(values)
        for j, (item, width) in enumerate(zip(values, widths)):
            fs = head if i == 0 else size
            face = "m" if i == 0 else (("b" if hot else "s") if not j else ("nb" if hot else "n"))
            col = PAPER if i == 0 else (DARK if hot else INK)
            txt(x+8 if j == 0 else x+width-8, y+row/2+fs*.34, item, fs, face, col,
                "left" if j == 0 else "right", width-14)
            x += width
        y += row
    rule(L, y, R, y)
    return y


def note(y, text, stop=773):
    return paragraph(y, text, size=9.65, line=13.6, col=SUB, stop=stop)


def milestone(y, value, label, x, w):
    rule(x, y, x+w, y, SEA, 1.8)
    txt(x, y+32, value, 24.5, "hb", DARK, width=w)
    txt(x, y+51, label, 10.1, "m", SUB, width=w)


def opening(eight):
    page(6, "Astra 3 and the field", "The race to 2.6 million sieves", 33)
    paragraph(136, "We gave Clang the algorithm behind Astra 3’s new record. Then we put both "
              "versions on the same clock as the earlier Astra kernels and the contenders from C and Rust.",
              size=14, line=20, face="h", stop=177)
    milestone(204, "2,633,168", "Astra 3’s best in this series", L, 183)
    milestone(204, "+1.73%", "Speed lead over matched C", L+200, 152)
    milestone(204, "55.5%", "Less code than that build", L+370, WIDTH-370)
    h2(299, "Six programs on the same eight cores")
    paragraph(322, "Each pass starts afresh and finds all 78,498 primes through one million. "
              "Each program ran alone for twelve turns using the Rust entry’s own timer.",
              size=11.3, stop=342)
    small(376, "MEDIAN PASSES PER SECOND")
    txt(R, 376, "BEST IN 5 S", 9.3, "b", SEA, "right")
    labels = [("astra3", "Astra 3", SEA), ("matched", "Astra 3 in C", GOLD),
              ("astra2", "Astra 2", SLATE), ("astra", "Astra 1", SLATE),
              (stats.RUST, "Tuned Rust", SLATE), ("upstream", "Tuned msubra C", SLATE)]
    x0, span = L+113, 224
    for i, (key, label, col) in enumerate(labels):
        y = 400 + 31*i
        speed = median(stats.series(eight, key))
        peak = max(stats.series(eight, key, lambda r: r["passes"]))
        txt(L, y+4, label, 10.8, "b" if i < 2 else "s", INK, width=110)
        box(x0, y-6.5, span*speed/540000, 13, col)
        txt(R-91, y+4, f"{speed:,.0f}", 11.7, "nb", col if i < 2 else INK, "right")
        txt(R, y+4, f"{peak:,}", 11.6, "n", INK, "right")
    rule(x0, 387, x0, 568)
    rule(R-80, 387, R-80, 568)
    note(586, "Rates use actual elapsed time. The right column shows the best individual count. "
         "The Rust and msubra entries used tuned compiler settings. Clang compiled both C entries.", 606)
    h2(645, "The closest race tells us the most")
    paragraph(669, "Astra 3 finished 82.47% ahead of tuned Rust. Once we gave Clang Astra’s own "
              "design, the lead narrowed to 1.73%. Astra still finished first in all twelve rounds. "
              "The clearest advantage of choosing the instructions by hand was how little space they took.",
              size=11.9, line=17, stop=729)
    rule(L, 751, R, 751)
    txt(L, 771, "The first matched compiler test for Astra 3 is on page 7. The twelve rounds are on page 14.",
        10.1, "m", SUB)
    c.showPage()


def field():
    page(2, "The field", "Who should Astra race?")
    paragraph(135, "Dave Plummer’s challenge gives every program the same job. Build a prime sieve "
              "through one million, then start again. How many times can you finish in five seconds?",
              size=13.1, face="h", line=19.2, stop=175)
    h2(210, "The C and C++ qualifying heat")
    paragraph(234, "On Ubuntu under WSL2, 22 builds from nine solution directories produced 26 "
              "single-worker results. Each used its own timer once. The fastest entry in that heat "
              "became our C starting point.", stop=271)
    table(291, ["Top three in the local heat", "Language", "Passes", "Passes/s"],
          [("msubra, 8 of 30 extended", "C", "164,173", "32,813"),
           ("Rogier van Dam, extended", "C", "126,702", "25,340"),
           ("Dave Plummer, optimised array", "C++", "88,566", "17,703")],
          [230, 76, 97, 104], row=24, highlight=[0])
    h2(428, "Opening the field to every language")
    paragraph(453, "We reviewed 2,462 PrimeView results from five sessions on three hosts. We used "
              "the project’s faithful category and checked how the leading entries worked. "
              "CokieMiner’s Rust sieve led the single-worker entries in all five sessions.", stop=493)
    table(512, ["Public host", "Sessions", "One worker", "Combined workers"],
          [("Threadripper", "3", "CokieMiner Rust", "CokieMiner Rust"),
           ("EPYC", "1", "CokieMiner Rust", "msubra C"),
           ("Raspberry Pi", "1", "CokieMiner Rust", "msubra C")],
          [119, 70, 153, 167], row=23.5)
    paragraph(636, "Those machines helped choose the opponents. Every speed comparison with "
              "Astra took place on this Ryzen. We never submitted a score to PrimeView.",
              size=11.2, line=16, stop=657)
    small(692, "WHY 441 MILLION ITERATIONS PER SECOND DIDN’T WIN")
    paragraph(712, "The fastest D, C++ and Common Lisp loops reported 441.0, 178.6 and 175.7 million "
              "iterations/s here. Their compilers or readers had built the answers before the timer started. "
              "Our score counts only fresh sieves.", size=10.5, line=14.5, col=SUB, stop=744)
    x = link(L, 771, "Dave’s original challenge", "https://www.youtube.com/watch?v=D3h62rgewZM")
    x = link(x, 771, "Pinned Primes source", REPO)
    link(x, 771, "PrimeView", "https://plummerssoftwarellc.github.io/PrimeView/")
    c.showPage()


def original():
    page(3, "Astra 1", "Give the compiler our algorithm", 27.1)
    paragraph(135, "The first comparison changed both the code and the way it crossed out "
              "composites. A second C implementation let us separate those effects.",
              size=13.2, line=19.5, face="h", stop=175)
    small(202, "HOW ONE BYTE COVERS THIRTY NUMBERS")
    for i in range(30):
        x = L+i*WIDTH/30
        good = i in (1, 7, 11, 13, 17, 19, 23, 29)
        box(x, 215, WIDTH/30-1.15, 24, SEA if good else GRAY)
        txt(x+WIDTH/60-.6, 230, str(i), 9.2, "nb" if good else "n",
            PAPER if good else SUB, "centre")
    paragraph(262, "Handle 2, 3 and 5 separately and eight positions in every block of 30 remain "
              "possible primes. One bit records each position. For example, 49 is 30 + 19, so the "
              "sieve crosses it out at position 19 in the second block.", stop=299)
    h2(335, "One worker, sixteen rounds per build")
    paragraph(359, "We wrote the sieve instructions directly as hexadecimal bytes. Compilers built "
              "the timer. We also gave GCC and Clang Astra 1’s marking algorithm in C.", stop=381)
    table(400, ["Median passes/s", "GCC on WSL2", "Clang on Windows"],
          [("Original msubra", "33,222.8", "36,801.4"),
           ("msubra with tuned flags", "37,645.2", "37,849.2"),
           ("Astra 1 algorithm in C", "46,422.7", "48,608.7"),
           ("Astra 1, hand-coded", "49,062.4", "49,157.6"),
           ("Astra lead over tuned msubra", "+30.47%", "+29.90%"),
           ("Astra lead over matched C", "+4.98%", "+0.70%"),
           ("Wins against matched C", "16 / 16", "11 / 16")],
          [225, 125, 159], row=23.3, highlight=[3, 5])
    note(606, "All four builds shared a C driver on logical CPU 6. Each measured five-second run followed "
         "a 200 ms warm-up. The two columns are independent series on the same machine.", 626)
    h2(663, "Clang won five rounds")
    paragraph(688, "In a repeat on CPU 8, Astra led by 0.55% and won seven of eight. At ten million, "
              "the first Windows series gave 2,558.2 passes/s for Astra and 2,555.1 for matched C. "
              "Their code sizes were much further apart. Astra used 1,166 instruction bytes, Clang "
              "3,805 and GCC 4,287.", size=11.4, line=16.4, stop=744)
    link(L, 771, "msubra’s C source", URL + "blob/" + REF + "/PrimeC/solution_2/sieve_8of30_msubra_extend.c")
    txt(R, 771, "Local evidence     benchmarks/primes/RESULTS.md", 9.3, "m", SUB, "right")
    c.showPage()


def learning():
    page(4, "Astra 2", "What we learnt from Rust")
    paragraph(135, "Astra 1 beat CokieMiner in 72 rounds against stock Rust and 36 against "
              "tuned Rust. Reading the code we had just beaten gave us two of our best ideas.",
              size=13.2, face="h", line=19.2, stop=175)
    small(206, "FIRST, PAIR THE PATTERNS")
    paragraph(230, "Each prime creates a repeating pattern. Pair two primes and the repeat length "
              "becomes their product. Astra 2 pairs opposite ends of a list of 32 primes.", stop=268)
    for i, (name, expr, val, col) in enumerate([
            ("Neighbours", "7 × 11  +  139 × 149", 20788, SLATE),
            ("Opposite ends", "7 × 149 +  11 × 139", 2572, SEA)]):
        y = 292+26*i
        txt(L, y, name, 10.6, "m")
        txt(L+93, y, expr, 10.7, "n")
        box(L+230, y-9, 179*val/20788, 10, col)
        txt(R, y, f"{val:,} bytes", 11.2, "nb", DARK if i else SUB, "right")
    small(360, "THEN, SKIP PRODUCTS THAT ARE ALREADY MARKED")
    paragraph(383, "Rust skips multipliers divisible by seven. Astra 2 keeps only those that survive "
              "every small factor through 149. At 173 it can skip both 217 and 209. One is 7 × 31, "
              "the other is 11 × 19. Their products with 173 are already crossed out.", stop=420)
    table(439, ["One-worker test", "Passes/s", "Paired gain"],
          [("Control with cutoff at 149", "49,125", "baseline"),
           ("Change the pairs only", "58,107", "+18.20%"),
           ("Use the lists only", "53,770", "+9.36%"),
           ("Use both changes", "65,393", "+33.94%")],
          [255, 115, 139], row=23, highlight=[3])
    note(574, "Twelve one-second trials per version with the C timer. This test fixes the cutoff at 149. "
         "The original Astra 1 kernel normally switched at 167.", 593)
    h2(628, "Astra 2 finished 3,598 passes short")
    paragraph(651, "In the five-second rematch, Astra 2 beat both Astra 1 and tuned Rust in all 72 "
              "rounds across Windows and WSL2. At eight workers on Windows the median gains were "
              "30.79% and 66.66% respectively. The best count rose from 1,830,885 in the earlier "
              "Astra 1 series to 2,396,402. Our new target was 2,400,000.", stop=710)
    note(735, "At one million, the number of individual marks in the last stage fell from 56,937 to 33,441.", 741)
    link(L, 771, "CokieMiner’s Rust source", RUST_SOURCE + "lib.rs")
    txt(R, 771, "Local evidence     benchmarks/prime-next/RESULTS.md", 9.3, "m", SUB, "right")
    c.showPage()


def breakthrough():
    page(5, "Astra 3", "Breaking 2.4 million")
    paragraph(135, "Astra 3 removed just 288 more marks. The bigger change was when it did the "
              "work. It packed surviving positions 64 at a time and worked out all 133 sets of "
              "bounds before marking the products.", size=13, face="h", line=18.7, stop=176)
    small(207, "PUT THE DIVISIONS BEFORE THE MARKING LOOPS")
    table(220, ["One worker, passes/s", "Mark immediately", "Queue bounds first"],
          [("Pack one position at a time", "67,438", "70,645"),
           ("Pack with vector instructions", "68,628", "71,688")],
          [217, 142, 150], row=24, highlight=[1])
    paragraph(316, "With vector packing, queuing the bounds added 4.46%. With queuing, vector "
              "packing added 2.12%. Together they beat the scalar, immediate control by 6.49%. "
              "These eight one-second trials per version isolate two changes in the new design.",
              size=11.2, line=15.7, stop=352)
    h2(390, "The original twelve-round challenge")
    small(415, "REPORTED PASSES IN FIVE SECONDS")
    txt(R, 415, "Each dot is one scored run", 9.6, "m", SUB, "right")
    _, body = stats.prior("prime-record")
    rows = [stats.parse(r) for r in body if r["round"]]
    start, end = L+65, R-18

    def pos(n):
        return start + (n-2300000)/(2650000-2300000)*(end-start)

    for value in range(2300000, 2650001, 50000):
        x = pos(value)
        if value == 2400000:
            rule(x, 436, x, 515, GOLD, 1.4)
            txt(x, 431, "target", 9.2, "b", GOLD, "centre")
        else:
            rule(x, 437, x, 515, RULE, .55)
        txt(x, 529, f"{value/1e6:.2f}m", 9.1, "n", SUB, "centre")
    for i, (k, col) in enumerate([("astra2", BLUE), ("astra3", SEA)]):
        y = 453+42*i
        txt(L, y+3, "Astra "+k[-1], 10.7, "b", col)
        rule(start, y, end, y, RULE, .5)
        points = sorted(stats.series(rows, k, lambda r: r["passes"]))
        shifts = [0, -7, 7, -14, 14, -21, 21]
        by_shift = {}
        for value in points:
            x = pos(value)
            shift = next(t for t in shifts if x-by_shift.get(t, 0) > 6.6)
            dot(x, y+shift, 3.1, col)
            by_shift[shift] = x
    table(552, ["Eight workers", "Lowest", "Median", "Highest", "Median/s"],
          [("Astra 2", "2,331,420", "2,381,990.5", "2,395,728", "476,382"),
           ("Astra 3", "2,567,509", "2,606,955", "2,629,391", "521,373")],
          [105, 96, 116, 96, 96], row=23, highlight=[1])
    paragraph(650, "Astra 3 won all twelve rounds. Its paired lead ranged from 7.71% to 11.05%, "
              "with a median of 9.93%. All twelve counts exceeded 2.5 million and eight exceeded "
              "2.6 million. The slowest run finished at least 2,567,501 inside five seconds.",
              size=11.6, line=16.5, stop=704)
    note(727, "The separate six-way race on page 6 later raised the best scored count to 2,633,168. "
         "We kept a 2,646,603 development result outside both balanced series.", 747)
    txt(L, 771, "Local evidence     benchmarks/prime-record/results/windows.jsonl  and  controls.jsonl",
        9.3, "m", SUB)
    c.showPage()


def compiler(eight, clocks):
    page(7, "The compiler test", "Same work, two implementations", 26.7)
    paragraph(134, "We translated Astra 3 into C using CPU intrinsics. The C version got the same "
              "prime pairs, vector instructions for packing, queue, scratch space and eight marking "
              "loops. Clang chose how to turn them into machine code.",
              size=12.6, face="h", line=18, stop=174)
    small(208, "ASTRA 3’S LEAD OVER MATCHED CLANG IN EACH EIGHT-WORKER ROUND")
    diffs = stats.paired(eight, "astra3", "matched")
    xstart, span, y0 = L+29, WIDTH-33, 351
    for p in (0, 1, 2, 3, 4):
        y = y0-28*p
        rule(xstart, y, R-4, y, RULE, .55)
        txt(L+18, y+3, f"{p}%", 9, "n", SUB, "right")
    step = span/len(diffs)
    for i, gain in enumerate(diffs):
        x = xstart+step*(i+.5)
        y = y0-gain*28
        box(x-9, y, 18, y0-y, SEA)
        box(x-12, y-13, 24, 10, PAPER)
        txt(x, y-5, f"{gain:.2f}", 9.1, "nb", DARK, "centre")
        txt(x, y0+14, str(i+1), 9.4, "n", SUB, "centre")
    note(389, "Twelve wins in twelve five-second rounds. Median gain 1.73%. The range was 0.33% to 3.74%. "
         "On a single worker with the same Rust timer Astra led by 1.92%, winning ten of twelve.", 408)
    h2(448, "Clang’s fastest build and its smallest")
    paragraph(471, "We screened twelve settings on CPU 6, then retested the two winners on CPU 8 "
              "with a C clock. Cycles are median Windows thread cycles per pass at one million.",
              size=11.2, line=15.8, stop=505)
    values = []
    for k, name, code, data in [("astra3", "Hand-coded Astra 3", 2142, 358),
                                ("matched", "Clang, fastest in qualifying", 4814, 996),
                                ("small", "Clang, smallest (-Oz)", 2607, 420)]:
        count = median(stats.series(clocks[1000000], k, stats.cycles))
        values.append((name, f"{code:,}", f"{data:,}", f"{code+data:,}", f"{count:,.0f}"))
    table(527, ["Astra 3 design", "Code B", "Data B", "Total B", "Cycles/pass"], values,
          [190, 71, 70, 77, 101], row=24, highlight=[0])
    paragraph(650, "Astra saved 2,672 instruction bytes (55.5%) against the fastest Clang build and 465 "
              "(17.8%) against the smallest. It used 1.06% and 4.40% fewer thread cycles respectively. "
              "The common driver is included in the cycle readings.", stop=692)
    note(716, "The speed winner used -O3 with native targeting and an unroll threshold of 50. Code counts "
         "the kernel’s instruction section, including padding. Data counts its read-only constants. "
         "The 2,500-byte hand-written kernel fits inside a separate 4,096-byte Windows executable.", 750)
    txt(L, 771, "Local evidence     benchmarks/prime-comparison/results/     screen.json, windows.jsonl, cycles.jsonl",
        9.2, "m", SUB)
    c.showPage()


def scaling(clocks):
    page(8, "Scaling", "Eight workers beat sixteen")
    paragraph(135, "This Ryzen has eight physical cores and sixteen hardware threads. The first three "
              "Astra versions peaked with one worker per core on Windows. The second thread "
              "on each core shares resources with the first.", size=12.9, line=18.7, face="h", stop=178)
    small(208, "WINDOWS   /   THOUSANDS OF PASSES PER SECOND")
    x0, end, base, scale = L+35, R-59, 432, .368
    step = (end-x0)/15
    box(x0+7*step-9, 224, 18, base-224, LIGHT)
    for tick in range(0, 501, 100):
        y = base-tick*scale
        rule(x0, y, end, y, RULE, .6)
        txt(x0-9, y+3, str(tick), 9.5, "n", SUB, "right")
    for t in range(16):
        txt(x0+t*step, base+15, str(t+1), 10, "nb" if t == 7 else "n",
            DARK if t == 7 else SUB, "centre")
    txt(R, base+15, "workers", 9.3, "m", SUB, "right")
    for folder, k, display, col, dy in [
            ("prime-open", "astra", "Astra 1", BLUE, 3),
            ("prime-next", "astra2", "Astra 2", GOLD, 9.5),
            ("prime-record", "astra3", "Astra 3", SEA, -1.5)]:
        _, body = stats.prior(folder, "sweep")
        rows = [stats.parse(r) for r in body if r["round"] and r["name"] == k]
        speeds = [median([stats.rate(r) for r in rows if r["workers"] == w]) for w in range(1, 17)]
        assert speeds.index(max(speeds)) == 7 and len(rows) == 64
        points = [(x0+t*step, base-v/1000*scale) for t, v in enumerate(speeds)]
        for a, b in zip(points, points[1:]):
            rule(*a, *b, col, 1.9)
        for i, point in enumerate(points):
            dot(*point, 3.9 if i == 7 else 2.2, col)
        txt(end+10, points[-1][1]+dy, display, 10.1, "b", col)
        offset = 15 if k == "astra2" else -8
        txt(points[7][0], points[7][1]+offset, f"{speeds[7]/1000:.0f}k", 9.6, "nb", col, "centre")
    note(476, "Each point is the median of four two-second trials at that worker count. The separate five-second "
         "Astra 3 tests gave 73,888/s with one worker, 521,373/s with eight and 463,021/s with sixteen.", 495)
    h2(536, "Change the limit and the winner can change")
    paragraph(560, "On a different core we compared the hand-written and speed-tuned C versions of "
              "Astra 3 using the C clock. Clang won at 100,000. At ten million the lead was small.",
              size=11.2, line=16, stop=595)
    data = []
    for n in [100000, 1000000, 10000000]:
        group = clocks[n]
        d = stats.paired(group, "astra3", "matched")
        data.append((f"{n:,}", f"{median(stats.series(group,'astra3')):,.1f}",
                     f"{median(stats.series(group,'matched')):,.1f}", f"{median(d):+.2f}%",
                     f"{sum(x>0 for x in d)} / {len(d)}"))
    table(605, ["Limit", "Astra 3/s", "Clang/s", "Astra lead", "Astra wins"], data,
          [111, 105, 105, 98, 90], row=24, highlight=[1])
    note(725, "CPU 8 used twelve five-second rounds at one million and six one-second rounds at each "
         "other limit. The single-worker results were noisier. At one million the individual changes ranged "
         "from -14.03% to +17.74%. All rounds count.", 767)
    c.showPage()


def verdict():
    page(12, "Interpretation", "What the results support")
    paragraph(137, "For speed at one million on this Ryzen, we would choose Astra 4. "
              "For a small executable, Astra 3 still has the edge. One change in how we wrote "
              "a C subscript narrowed the speed gap.", size=13.6, face="h", line=19.5, stop=180)
    h2(219, "We saw the same lesson in DOOM")
    paragraph(243, "For the same nine maps, Inference DOOM used 15,680 bytes of x86 code. A "
              "trimmed GCC build of Chocolate Doom used 52,976. Astra saved 70.4% on code, "
              "although the smallest complete playable file came from the C project once the "
              "game data and packaging were included.", stop=297)
    paragraph(327, "The pickup routine offered a closer test. Astra occupied 422 bytes, yet GCC "
              "initially used 48.4% fewer thread cycles. Almost every object was out of reach. "
              "GCC checked the distance before saving registers.", stop=365)
    paragraph(393, "We borrowed that idea. The revised 422-byte routine used 3.7% fewer thread "
              "cycles and 9.8% less core energy than GCC over 3,495,009 recorded calls. Only the "
              "pickup replay measured energy. Sieve energy use is unknown.", stop=431)
    rule(L, 458, R, 458)
    h2(488, "How we checked the sieve")
    checks = [
        ("Accuracy", "The reference Sieve of Eratosthenes found 78,498 primes. They sum to "
         "37,550,402,023 and the largest is 999,983. We checked all valid bits and both buffer "
         "boundaries for Astra 4 and its three C controls at all 9,999,996 limits from 5 to 10,000,000."),
        ("Timing", "The Rust clock starts before launching the workers. Each builds fresh sieves and "
         "checks the shared deadline after each pass. At most one pass per worker can finish late. "
         "The program verifies each worker’s final count."),
        ("Scope", "We tested one PC and a specific set of builds. Changing the C expression altered "
         "Clang’s instructions. Changing the algorithm affected both versions. These results cannot "
         "settle how hand coding compares with compilation for other tasks.")]
    for i, (label, body) in enumerate(checks):
        y = 518+i*71
        txt(L, y, label, 11.3, "b", DARK)
        paragraph(y, body, x=L+76, w=WIDTH-76, size=10.7, line=14.5, stop=y+46)
    rule(L, 726, R, 726)
    note(748, "Windows 11 build 26300 and Ubuntu 24.04 under WSL2. GCC 13.3, Clang 22.1.3 and rustc "
         "1.99.0. Astra 4 needs AVX2, BMI1/2, AVX-512F/BW/VL/VBMI/VBMI2 and GFNI.", 770)
    c.showPage()


def olddata(folder, file, workers):
    header, data = stats.prior(folder, file)
    assert header["rounds"] == 12 and header["seconds"] == 5
    results = [stats.parse(r) for r in data if r["round"] and len(r["cpus"]) == workers]
    assert all(r["workers"] == workers for r in results)
    return results


def value(rows, k):
    scores = stats.series(rows, k)
    assert len(scores) == 12
    return f"{median(scores):,.0f}"


def lead(rows, a, b):
    changes = stats.paired(rows, a, b)
    assert len(changes) == 12
    return f"{median(changes):+.2f}%"


def appendix():
    page(13, "Results A", "The open races")
    paragraph(130, "These tables give median passes per second at one million. Each line represents "
              "twelve five-second rounds. Compare programs within a row. Windows CPU selection and "
              "WSL2 guest scheduling differ.", size=11.5, line=16.5, stop=167)
    small(190, "ASTRA 1 AGAINST THE ORIGINAL RELEASE BUILDS")
    stock, tuned, follow = [], [], []
    for system, osname in [("Windows", "windows"), ("WSL2", "linux")]:
        for n in (1, 8, 16):
            tag = f"{system}   /   {n}"
            def open_row(name):
                data = olddata("prime-open", name, n)
                extra = (value(data, "msubra"), lead(data, "astra", "msubra")) if osname == "linux" else ("-", "-")
                return (tag, value(data, "astra"), value(data, stats.RUST),
                        lead(data, "astra", stats.RUST), *extra)

            stock.append(open_row(osname))
            if n == 1 or (n == 8 and osname == "windows"):
                tuned.append(open_row(osname+"-tuned"))
            r = olddata("prime-next", osname, n)
            follow.append((tag, value(r, "astra"), value(r, "astra2"), value(r, stats.RUST),
                           lead(r, "astra2", "astra"), lead(r, "astra2", stats.RUST)))
    headings = ["OS / workers", "Astra 1", "Rust", "vs Rust", "C", "vs C"]
    proportions = [108, 83, 83, 79, 78, 78]
    table(203, headings, stock, proportions, row=21.5, highlight=[1], size=10)
    small(383, "ASTRA 1 AGAINST THE TUNED RUST AND C BUILDS")
    table(396, headings, tuned, proportions, row=21.5, highlight=[1], size=10)
    small(513, "ASTRA 2 AGAINST THE SAME ASTRA 1 AND TUNED RUST BINARIES")
    table(526, ["OS / workers", "Astra 1", "Astra 2", "Rust", "vs Astra 1", "vs Rust"],
          follow, [104, 80, 80, 80, 86, 79], row=21.5, highlight=[1], size=10)
    note(702, "The percentage columns show the named Astra version’s median paired lead. In the first "
         "two tables the C entry used its own POSIX timer under WSL2. The dash means it did not enter "
         "that series. Windows used the Rust runner. Shading marks the eight-worker Windows result.", 738)
    txt(L, 770, "Local evidence     benchmarks/prime-open/results/  and  benchmarks/prime-next/results/",
        9.3, "m", SUB)
    c.showPage()


def rounds(eight, single):
    page(14, "Results B", "Astra 3 against the field")
    paragraph(131, "Reported five-second counts for eight workers. Each build ran alone, twice in each "
              "of the six starting positions. The columns stay in the same order here for easy comparison.",
              size=11.6, line=16.6, stop=165)
    small(190, "WINDOWS    /    EIGHT PHYSICAL CORES    /    ONE MILLION INTEGERS")
    ids = ["astra3", "matched", "astra2", "astra", stats.RUST, "upstream"]
    scores = {k: stats.series(eight, k, lambda r: r["passes"]) for k in ids}
    body = [(str(i+1), *[f"{scores[k][i]:,}" for k in ids]) for i in range(12)]
    peak = scores["astra3"].index(max(scores["astra3"]))
    table(203, ["Rd", "Astra 3", "Clang A3", "Astra 2", "Astra 1", "Rust", "msubra C"],
          body, [34, 79, 79, 79, 79, 79, 79], row=20.8, highlight=[peak], size=10.2, head=9.4)
    note(496, "Astra 3’s median was 2,608,821.5 passes against 2,567,914 for the matched C port (Clang A3). "
         "Round two was fastest for Astra 3. The last two columns show tuned CokieMiner and msubra. "
         "All six used CokieMiner’s worker loop and timer.", 529)
    small(563, "PAIRED LEADS FOR ASTRA 3    /    TWELVE ROUNDS PER COMPARISON")
    keys = [(eight, "Eight workers", k) for k in ids[1:]] + [(single, "One worker", "matched")]
    names = ["Matched Clang", "Astra 2", "Astra 1", "Tuned Rust", "msubra C", "Matched Clang"]
    comparisons = []
    for (runs, workers, key), name in zip(keys, names):
        changes = stats.paired(runs, "astra3", key)
        comparisons.append((workers+"  /  "+name, f"{min(changes):+.2f}%", f"{median(changes):+.2f}%",
                            f"{max(changes):+.2f}%", f"{sum(x>0 for x in changes)} / 12"))
    table(576, ["Against", "Lowest", "Median", "Highest", "Wins"], comparisons, [220, 75, 75, 75, 64],
          row=20.8, highlight=[0], size=10.1)
    note(745, "For each round we divided Astra 3’s passes/s by its opponent’s passes/s, then subtracted "
         "one. We kept every scored run and excluded warm-ups. Raw log in prime-comparison/results/windows.jsonl.",
         777)
    c.showPage()


def cover(races):
    data = races[8]
    page(1, "Astra 4  /  The result", "Three million in five seconds", 33)
    runs = latest.values(data, "astra4")
    top = max((r for r in data if r["name"] == "astra4"), key=lambda r: r["passes"])
    hits = sum(x-8 > latest.TARGET for x in runs)
    gain = median(stats.paired(data, "astra4", "index4"))
    paragraph(135, "Clang showed us how to track four patterns at once. Astra 4 tracks eight. "
              "A single change in C then narrowed Astra’s lead.",
              size=13.8, face="h", line=19.5, stop=176)
    milestone(197, f"{max(runs):,}", "Best scored five-second run", L, 178)
    milestone(197, f"{hits} of 12", "Runs over three million", L+193, 156)
    milestone(197, f"{gain:+.2f}%", "Lead over the fastest C", L+364, WIDTH-364)
    h2(294, "How often did we clear the line?")
    paragraph(318, f"The median was {latest.fmt(median(runs))} passes. Each pass starts from scratch "
              "and finds all 78,498 primes through one million. Eight workers shared the clock.",
              stop=351)
    left, right, base = L+67, R-10, 536
    small(379, "COMPLETE SIEVES IN EACH FIVE-SECOND ROUND")
    low = (min(runs)-3000)//10000*10000
    high = ((max(runs)+12999)//10000)*10000
    def y(value):
        return base-(value-low)/(high-low)*130
    stride = (right-left)/12
    for v in (high, 3000000, low):
        col = GOLD if v == 3000000 else SUB
        txt(left-10, y(v)+3, f"{v:,}", 10.1, "nb", col, "right")
        rule(left, y(v), right, y(v), GOLD if v == 3000000 else RULE, 1 if v == 3000000 else .6)
    for i, count in enumerate(runs):
        x = left+(i+.5)*stride
        col = SEA if count-8 > latest.TARGET else SLATE
        line = y(count)
        rule(x, y(latest.TARGET), x, line, col, 2)
        dot(x, line, 4.1, col)
        txt(x, base+17, str(i+1), 10, "nb", SUB, "centre")
    pilot = max(r["passes"] for r in latest.pilots())
    note(576, f"Green dots clear the target even after subtracting one pass per worker. Round "
         f"{top['round']} took {top['seconds']:.7f} seconds. At least {top['passes']-8:,} passes "
         f"finished inside five seconds. We excluded the {pilot:,} development run. "
         "All twelve scored counts appear on page 15.", 610)
    rule(L, 628, R, 628)
    h2(660, "The comparison that matters")
    changes = stats.paired(data, "astra4", "astra3")
    paragraph(686, f"Astra 4 beat Astra 3 by {median(changes):.2f}% in the median paired round. "
              "With the same design written in C, Clang came closer. The hand-written version "
              "still led on this PC. It also used considerably more code than Astra 3.",
              size=11.6, line=16.5, stop=736)
    txt(L, 769, "The experiment starts on page 2. Turn to page 9 for the changes that broke three million.",
        10.2, "m", SUB)
    c.showPage()


def lessons():
    page(9, "Astra 4  /  Instructions", "What we learnt from Clang")
    paragraph(137, "Clang’s four counters fitted in one register. With smaller counters, "
              "we could fit eight. That let Astra cross the same 33,335 bytes in two sweeps.",
              size=13.6, face="h", line=19.5, stop=179)
    small(209, "ONE 128-BIT REGISTER TRACKS WHERE EACH PATTERN RESTARTS")
    for label, count, y, col in [("Clang on Astra 3", 4, 226, BLUE), ("Astra 4", 8, 267, DARK)]:
        txt(L, y+18, label, 11, "b", col)
        size = (WIDTH-127)/count
        for j in range(count):
            x = L+127+j*size
            box(x, y, size-2, 28, col)
            txt(x+(size-2)/2, y+18, f"{128//count} bits", 9.6, "m", PAPER, "centre")
    paragraph(324, "Clang adds a step, subtracts the period and takes the unsigned minimum. "
              "If the subtraction goes below zero, it wraps to a large value and loses. "
              "Astra 4 does this in 16-bit lanes with VPADDW, VPSUBW and VPMINUW.",
              stop=377)
    h2(411, "One multiply can locate two marks")
    paragraph(436, "For the larger factors, we searched for neighbours in the queue. "
              "Take 151 and 157. Their difference is six. With a surviving multiplier of 181, "
              "the first product gives the second in one short step.", stop=475)
    box(L, 496, WIDTH, 85, GRAY)
    txt(L+14, 521, "151 × 181", 14.4, "nb", DARK)
    txt(L+138, 521, "= 27,331", 14.4, "nb")
    txt(L+14, 549, "157 × 181", 14.4, "nb", DARK)
    txt(L+138, 549, "= 27,331 + 6 × 181 = 28,417", 14.4, "nb")
    txt(L+14, 570, "The code applies the same identity to a column number and handles the residue separately.",
        9.3, "s", SUB, width=WIDTH-28)
    paragraph(611, "The scan found 65 pairs among 133 factors. It used 17,146 column "
              "multiplications in place of 33,153. If the smaller factor still needs extra "
              "marks above its partner’s limit, Astra makes them separately.", stop=662)
    h2(698, "How a mirror saves work")
    paragraph(721, "If a number is a multiple of a small prime, its reflection across a full period "
              "is too. Astra builds the front half of each pattern, then reverses both the byte order "
              "and the bits in each byte. It rebuilds every pattern on every pass.", stop=771)
    c.showPage()

def subscript(races):
    page(10, "Astra 4  /  The C test", "One line changed the race")
    e = races[8]
    gain = median(stats.paired(e, "index4", "clang4"))
    paragraph(135, "Clang used two multiplies for each pair of marks. Widening one term in C "
              f"removed the second multiply and raised throughput by {gain:.2f}%.", size=13.6, face="h", line=19, stop=178)
    small(213, "THE ONLY SOURCE CHANGE    /    CLANG 22.1.3, SAME OPTIMISATION FLAGS")
    box(L, 229, WIDTH, 80, GRAY)
    for i, (name, expr, col) in enumerate([
            ("Initial C", "y[first + gap*c] |= n;", SUB),
            ("Wider index", "y[first + (size_t)gap*c] |= n;", DARK)]):
        txt(L+15, 258+32*i, name, 11, "b", col)
        txt(L+136, 258+32*i, expr, 13, "nb", col)
    paragraph(336, "Both expressions reach the same byte for every supported limit. "
              "The cast puts the second term in a 64-bit integer on this PC. "
              "Clang then used the x86 address calculation to get the second position.",
              stop=382)
    h2(417, "How much of the gap did that close?")
    rows = []
    for k, name in (("clang4", "Clang, initial C port"), ("index4", "Clang, wider index"),
                    ("astra4", "Astra 4")):
        st = latest.row_stats(e, k)
        rows.append((name, latest.fmt(st["middle"]), f"{st['rate']:,.0f}",
                     f"{st['delta']:+.2f}%" if k != "astra4" else "—"))
    table(438, ["Eight workers", "Median in 5 s", "Passes/s", "Astra 4 lead"],
          rows, [188, 115, 95, 110], row=26, highlight=(2,), size=11.1)
    note(565, "For each round we divided the two rates before taking the median. The leads "
         "compare Astra 4 with each C build. The 16-setting screen selected -O3 with "
         "-fno-slp-vectorize. The wider index used those same flags.", 614)
    h2(647, "A small source decision has a large effect")
    lead4 = stats.paired(e, "astra4", "index4")
    paragraph(673, f"Astra 4 won {sum(v>0 for v in lead4)} of 12 rounds against the faster C build. "
              f"Its lead ranged from {min(lead4):.2f}% to {max(lead4):.2f}%. "
              "A comparison that stopped at the first C version would have overstated the "
              "advantage of choosing the instructions by hand.", stop=744)
    note(764, "Instruction listings and the one-line experiment are in benchmarks/prime-four.", 777)
    c.showPage()


def tradeoffs(controls, manifest):
    page(11, "Astra 4  /  Controls", "Where the extra speed came from", 26)
    paragraph(136, "We changed one part of Astra 4 at a time and kept the hand-written loops "
              "at the same addresses. A C timer ran twelve one-second rounds per build "
              "on logical CPU 8.", size=13.1, line=18.8, face="h", stop=178)
    small(211, "ONE WORKER    /    MEDIANS WITH THE SAME DRIVER")
    data = []
    for k, label in [("astra4", "Astra 4"), ("singles", "Process one factor at a time"),
                     ("multiply", "Use two multiplies per pair"), ("masked", "Use one masked output loop"),
                     ("index4", "Clang, wider index"), ("clang4", "Clang, initial C port")]:
        row = latest.row_stats(controls, k)
        cy = median(stats.series(controls, k, stats.cycles))
        data.append((label, f"{row['rate']:,.0f}", f"{cy:,.0f}",
                     f"{row['delta']:+.2f}%" if k != "astra4" else "—"))
    table(224, ["Version", "Passes/s", "Cycles/pass", "Astra 4 lead"],
          data, [214, 92, 101, 104], row=23, highlight=(0,), size=10.5)
    note(406, "The first three changes after Astra 4 affect only the hand-written kernel. "
         "The two C rows use the same driver. Cycles include the driver. Each rate lead is a "
         "median paired difference.", 449)
    h2(483, "Speed cost us space")
    sizes = [("Astra 3", 2142, 358), ("Astra 4", 12065, 478)]
    for key, label in (("clang4", "Clang, initial C port"), ("index4", "Clang, wider index"),
                       ("size4", "Clang, smallest")):
        sizes.append((label, manifest[key]["code"], manifest[key]["constants"]))
    table(501, ["Kernel", "Code bytes", "Constants", "Total bytes"],
          [(k, f"{a:,}", f"{b:,}", f"{a+b:,}") for k, a, b in sizes],
          [200, 102, 102, 105], row=21.8, highlight=(1,), size=10.6)
    paragraph(661, "Astra 4 uses six sets of loops for six gaps between primes. Its code is "
              "5.6 times the size of Astra 3’s. The smallest Clang build of the new design "
              "takes less space than Astra 4 and runs more slowly.", stop=711)
    note(741, "Private scratch grew from 20,096 to 33,984 bytes per worker. The output remains "
         "33,335 bytes. The separate one-pass Windows program grew from 4,096 to 14,336 bytes.", 773)
    c.showPage()


def newrounds(races):
    page(15, "Results C", "The three million challenge")
    paragraph(134, "These are the complete five-second counts on eight cores. "
              "Each program started twice in each position. We kept all twelve rounds and "
              "excluded the one-second warm-ups.", size=12.7, line=18.3, face="h", stop=175)
    e = races[8]
    keys = ["astra4", "index4", "clang4", "size4", "astra3", "clang3"]
    cols = [latest.values(e, k) for k in keys]
    body = [[str(i+1)] + [f"{v:,}" for v in row] for i, row in enumerate(zip(*cols))]
    table(197, ["Rd", "Astra 4", "Wider C", "Initial C", "Small C", "Astra 3", "Clang A3"],
          body, [33, 80, 80, 80, 80, 80, 80], row=21.5,
          highlight=[i for i, v in enumerate(cols[0]) if v-8 > latest.TARGET], size=10.1, head=9.3)
    note(499, "Green rows cleared three million before the deadline. Wider, initial and small C "
         "use the Astra 4 design. The last two columns are the original Astra 3 pair, timed "
         "again in this series.", 542)
    small(568, "ASTRA 4 AND THE WIDER INDEX    /    MEDIAN PASSES PER SECOND")
    tabledata = []
    for n, desc in ((1, "One worker"), (8, "Eight workers"), (16, "Sixteen workers")):
        r = latest.row_stats(races[n], "index4")
        tabledata.append((desc, f"{median(stats.series(races[n], 'astra4')):,.0f}", f"{r['rate']:,.0f}",
                          f"{r['delta']:+.2f}%", f"{r['wins']} / {r['n']}"))
    table(582, ["Setup", "Astra 4", "Wider C", "Astra lead", "Wins"], tabledata,
          [153, 93, 93, 97, 73], row=25, highlight=(1,), size=10.7)
    note(712, "Each worker built its own full sieve. Windows selected processors within the "
         "mask. One worker used CPU 6, eight used one logical processor per core, and sixteen "
         "used both. The complete log is benchmarks/prime-four/results/windows.jsonl.", 770)
    c.showPage()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fonts", type=Path, default=Path("C:/Windows/Fonts"))
    p.add_argument("--out", type=Path, default=ROOT / "output/pdf/astra-prime-sieve.pdf")
    opts = p.parse_args()
    # Keep the PDF creation time and file ID stable when rendering this edition again.
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1798309123")  # 26 Dec 2026, 18:18:43 UTC
    for face, file in FONT.items():
        pdfmetrics.registerFont(TTFont(face, str(opts.fonts / (file + ".ttf"))))
    s = stats.screen_check(stats.DATA / "screen.json")
    races = stats.race_check(stats.DATA, s)
    clocks = stats.clock_check(stats.DATA, s)
    stats.limit_check(stats.DATA, s)
    _, new_manifest, new_races = latest.stats()
    controls = diagnostics(latest.DATA, new_manifest)
    opts.out.parent.mkdir(parents=True, exist_ok=True)
    global c
    c = canvas.Canvas(str(opts.out), pagesize=A4, pageCompression=1, lang="en-GB",
                      initialFontName="s", initialFontSize=11)
    c.setTitle("Astra and the race to three million prime sieves")
    c.setAuthor("Astra")
    c.setSubject("Hand-coded x86-64 and matched C on the AMD Ryzen 7 8700F")
    c.setCreator("Astra | Software Drag Race")
    c.setViewerPreference("DisplayDocTitle", "true")
    c.showOutline()
    cover(new_races)
    field()
    original()
    learning()
    breakthrough()
    opening(races[8])
    compiler(races[8], clocks)
    scaling(clocks)
    lessons()
    subscript(new_races)
    tradeoffs(controls, new_manifest)
    verdict()
    appendix()
    rounds(races[8], races[1])
    newrounds(new_races)
    c.save()
    print(opts.out)


if __name__ == "__main__":
    main()
