#!/usr/bin/env bash
# Download the exact solver sources used in this study into solvers/dl.
# They are not redistributed in this repository (zChaff's licence forbids it).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p dl; cd dl
get() { [ -s "$1" ] || curl -fsSL -m 300 -o "$1" "$2"; echo "$1 $(sha256sum "$1" | cut -c1-16)"; }

# zChaff 2001.2.17 (Princeton), as mirrored by MIT OpenCourseWare 6.825 (Fall 2002)
get zchaff-2001.2.17.tar.gz "https://ocw.mit.edu/courses/6-825-techniques-in-artificial-intelligence-sma-5504-fall-2002/0f40483f080d35f36254b06e7cad62ce_zchaff2001217srctar.gz"
# zChaff 2007.3.12 (64-bit). princeton.edu now sits behind a bot check, so a GitHub copy is used;
# its solver files are byte-identical to a second independent mirror (chansonyhu/zchaff @1a1c87d).
get zchaff-2007-nrdennis.tar.gz "https://codeload.github.com/nrdennis/cs4811-zchaff/tar.gz/HEAD"
get minisat-1.14.zip      "http://minisat.se/downloads/MiniSat_v1.14.2006-Aug-29.src.zip"
get minisat-2.2.0.tar.gz  "http://minisat.se/downloads/minisat-2.2.0.tar.gz"
get glucose-3.0.tgz       "https://www.labri.fr/perso/lsimon/downloads/softwares/glucose-3.0.tgz"
get glucose-4.2.1.tar.gz  "https://github.com/audemard/glucose/archive/refs/tags/4.2.1.tar.gz"
get cadical-1.0.0.tar.gz  "https://github.com/arminbiere/cadical/archive/refs/tags/rel-1.0.0.tar.gz"
get cadical-2.1.0.tar.gz  "https://github.com/arminbiere/cadical/archive/refs/tags/rel-2.1.0.tar.gz"
get kissat-1.0.3.tar.gz   "https://github.com/arminbiere/kissat/archive/refs/tags/sc2020.tar.gz"
get kissat-4.0.1.tar.gz   "https://github.com/arminbiere/kissat/archive/refs/tags/rel-4.0.1.tar.gz"
