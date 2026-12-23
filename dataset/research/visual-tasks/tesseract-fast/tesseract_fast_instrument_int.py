"""Extend the compute dataset's Tesseract instrumentation to the integer matrix path.

The dataset's research/ocr/instrument.py counts multiply-accumulates in the
float path (MatrixDotVectorInternal). tessdata_fast models are integer models
and go through WeightMatrix::MatrixDotVector(const int8_t*, TFloat*), which
that script does not touch. This adds the same two counters there: rows x
(columns - 1) multiply-accumulates and one bias add per row.

Usage: python3 tesseract_fast_instrument_int.py ENGINE_SOURCE_DIR   (after the dataset's instrument.py)
"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "src/lstm/weightmatrix.cpp"
s = p.read_text()
old = "  assert(int_mode_);\n  if (IntSimdMatrix::intSimdMatrix) {"
assert s.count(old) == 1
s = s.replace(old, "  assert(int_mode_);\n  dataset_neural_audit.dot_mac += static_cast<unsigned long long>(wi_.dim1())*(wi_.dim2()-1);\n  dataset_neural_audit.bias_add += static_cast<unsigned long long>(wi_.dim1());\n  ++dataset_neural_audit.matrix_calls;\n  if (IntSimdMatrix::intSimdMatrix) {")
p.write_text(s)
