"""Docs-viewer views — browse and render Markdown documentation."""

import os
from pathlib import Path

from django.conf import settings
from django.http import Http404
from django.shortcuts import render

try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False


def _get_docs_dir():
    """Return the absolute path to the docs directory."""
    base = getattr(settings, 'AUTONOMOUS_JET_UAV_PATH', '')
    if base:
        docs_dir = Path(base) / 'docs'
    else:
        docs_dir = Path(settings.BASE_DIR).parent / 'autonomous-jet-uav' / 'docs'
    return docs_dir


def doc_list(request):
    """List all .md files in the autonomous-jet-uav/docs/ directory."""
    docs_dir = _get_docs_dir()
    doc_files = []

    if docs_dir.exists() and docs_dir.is_dir():
        for md_file in sorted(docs_dir.rglob('*.md')):
            rel_path = md_file.relative_to(docs_dir)
            try:
                file_size = md_file.stat().st_size
            except OSError:
                file_size = 0

            if file_size >= 1024 * 1024:
                size_display = f"{file_size / (1024 * 1024):.1f} MB"
            elif file_size >= 1024:
                size_display = f"{file_size / 1024:.1f} KB"
            else:
                size_display = f"{file_size} B"

            doc_files.append({
                'name': md_file.name,
                'rel_path': str(rel_path).replace('\\', '/'),
                'file_size': file_size,
                'size_display': size_display,
                'parent': str(rel_path.parent).replace('\\', '/') if str(rel_path.parent) != '.' else '',
            })

    context = {
        'doc_files': doc_files,
        'docs_dir': str(docs_dir),
        'docs_exist': docs_dir.exists(),
    }
    return render(request, 'docs_viewer/list.html', context)


def doc_render(request, doc_path):
    """Read a specific .md file and render it to HTML."""
    docs_dir = _get_docs_dir()
    full_path = docs_dir / doc_path

    # Security check: make sure resolved path is still inside docs_dir
    try:
        resolved = full_path.resolve()
        resolved_docs = docs_dir.resolve()
        if not str(resolved).startswith(str(resolved_docs)):
            raise Http404("Gecersiz dosya yolu.")
    except (OSError, ValueError):
        raise Http404("Dosya bulunamadi.")

    if not full_path.exists() or not full_path.is_file():
        raise Http404("Dosya bulunamadi.")

    try:
        content = full_path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        raise Http404("Dosya okunamadi.")

    if HAS_MARKDOWN:
        extensions = ['codehilite', 'fenced_code', 'tables', 'toc', 'nl2br']
        extension_configs = {
            'codehilite': {
                'css_class': 'highlight',
                'linenums': False,
                'guess_lang': True,
            },
        }
        md = markdown.Markdown(extensions=extensions, extension_configs=extension_configs)
        html_content = md.convert(content)
        toc = getattr(md, 'toc', '')
    else:
        html_content = f"<pre>{content}</pre>"
        toc = ''

    context = {
        'doc_path': doc_path,
        'doc_name': full_path.name,
        'html_content': html_content,
        'toc': toc,
    }
    return render(request, 'docs_viewer/render.html', context)
