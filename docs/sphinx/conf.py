"""Sphinx configuration for Design Reference Catalog API documentation."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

project = "Design Reference Catalog (web-app_for_design-references)"
copyright = "2026, Andrii Voloshyn (KN-31)"
author = "Andrii Voloshyn"
release = "1.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_include_init_with_doc = True
napoleon_use_param = True
napoleon_use_rtype = True
napoleon_use_ivar = True
napoleon_custom_sections = [("Contract", "params_style"), ("Traceability", "notes_style")]

autodoc_member_order = "bysource"
autodoc_typehints = "description"

templates_path = ["_templates"]
exclude_patterns = ["_build"]

html_theme = "alabaster"
html_title = "Design Reference Catalog API Docs v1.1.0"
