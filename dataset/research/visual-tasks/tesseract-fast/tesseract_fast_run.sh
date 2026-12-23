#!/bin/sh
# Build Tesseract 5.5.1 with the dataset's counters plus the integer-path counter,
# then run phototest.tif through the English tessdata_fast model.
# Usage: sh tesseract_fast_run.sh WORK_DIR   (WORK_DIR holds src/tesseract-5.5.1 and data/{eng.traineddata,phototest.tif,phototest.gold.txt})
set -eu
W=$1
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DS="$HERE/../../ocr"   # dataset/research/ocr when this folder sits at dataset/research/visual-tasks/tesseract-fast
python3 "$DS/instrument.py" "$W/src/tesseract-5.5.1"
python3 "$HERE/tesseract_fast_instrument_int.py" "$W/src/tesseract-5.5.1"
cmake -S "$W/src/tesseract-5.5.1" -B "$W/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -DBUILD_TRAINING_TOOLS=OFF \
  -DDISABLE_ARCHIVE=ON -DDISABLE_CURL=ON -DFAST_FLOAT=ON -DGRAPHICS_DISABLED=ON -DOPENMP_BUILD=OFF > "$W/configure.log" 2>&1
cmake --build "$W/build" -j 2 > "$W/build.log" 2>&1
"$W/build/bin/tesseract" "$W/data/phototest.tif" "$W/fast-audit" --tessdata-dir "$W/data" -l eng --oem 1 --psm 3 2> "$W/fast-audit.log"
cmp "$W/fast-audit.txt" "$W/data/phototest.gold.txt" && echo OUTPUT_IDENTICAL_TO_GOLD >> "$W/fast-audit.log"
cat "$W/fast-audit.log"
