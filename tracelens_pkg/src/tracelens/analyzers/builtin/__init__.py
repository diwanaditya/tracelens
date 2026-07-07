"""Built-in analyzers, registered in priority order (last registered = checked first)."""

from tracelens.analyzers.builtin.attribute_error import AttributeErrorAnalyzer
from tracelens.analyzers.builtin.generic import GenericAnalyzer
from tracelens.analyzers.builtin.import_error import ImportErrorAnalyzer
from tracelens.analyzers.builtin.index_error import IndexErrorAnalyzer
from tracelens.analyzers.builtin.key_error import KeyErrorAnalyzer
from tracelens.analyzers.builtin.type_error import TypeErrorAnalyzer

__all__ = [
    "AttributeErrorAnalyzer",
    "GenericAnalyzer",
    "ImportErrorAnalyzer",
    "IndexErrorAnalyzer",
    "KeyErrorAnalyzer",
    "TypeErrorAnalyzer",
]

BUILTIN_ANALYZERS = [
    # Order matters only as a default priority; the generic fallback goes
    # first so it's checked last (registry checks most-recently-registered first).
    GenericAnalyzer,
    IndexErrorAnalyzer,
    KeyErrorAnalyzer,
    ImportErrorAnalyzer,
    TypeErrorAnalyzer,
    AttributeErrorAnalyzer,
]
