"""
Markdown to PDF Converter

This script converts a Markdown file to a professionally styled PDF document.
Uses markdown2 for MD to HTML conversion and WeasyPrint for HTML to PDF.

Requirements:
    pip install markdown2 weasyprint pygments

Usage:
    python scripts/convert_to_pdf.py
"""

import os
import sys
from pathlib import Path
from datetime import datetime

try:
    import markdown2
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("\nPlease install required packages:")
    print("  pip install markdown2 weasyprint pygments")
    sys.exit(1)


# Paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
INPUT_FILE = REPORTS_DIR / "final_report.md"
OUTPUT_FILE = REPORTS_DIR / "final_report.pdf"


# Professional CSS styling for the PDF
CSS_STYLE = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono&display=swap');

@page {
    size: A4;
    margin: 2cm 2.5cm;
    @top-center {
        content: "Medical Telegram Warehouse - Final Report";
        font-size: 9pt;
        color: #666;
    }
    @bottom-center {
        content: "Page " counter(page) " of " counter(pages);
        font-size: 9pt;
        color: #666;
    }
}

body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 11pt;
    line-height: 1.6;
    color: #1a1a2e;
    max-width: 100%;
}

h1 {
    font-size: 24pt;
    font-weight: 700;
    color: #0f3460;
    border-bottom: 3px solid #e94560;
    padding-bottom: 10px;
    margin-top: 0;
    margin-bottom: 20px;
}

h2 {
    font-size: 18pt;
    font-weight: 600;
    color: #16213e;
    margin-top: 30px;
    margin-bottom: 15px;
    border-bottom: 2px solid #eee;
    padding-bottom: 8px;
    page-break-after: avoid;
}

h3 {
    font-size: 14pt;
    font-weight: 600;
    color: #1a1a2e;
    margin-top: 25px;
    margin-bottom: 12px;
    page-break-after: avoid;
}

h4 {
    font-size: 12pt;
    font-weight: 600;
    color: #333;
    margin-top: 20px;
    margin-bottom: 10px;
}

p {
    margin-bottom: 12px;
    text-align: justify;
}

a {
    color: #e94560;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 20px 0;
    font-size: 10pt;
    page-break-inside: avoid;
}

th {
    background-color: #0f3460;
    color: white;
    font-weight: 600;
    padding: 12px 10px;
    text-align: left;
    border: 1px solid #0f3460;
}

td {
    padding: 10px;
    border: 1px solid #ddd;
    vertical-align: top;
}

tr:nth-child(even) {
    background-color: #f8f9fa;
}

tr:hover {
    background-color: #e8f4f8;
}

code {
    font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 9pt;
    background-color: #f4f4f4;
    padding: 2px 6px;
    border-radius: 3px;
    color: #e94560;
}

pre {
    font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 9pt;
    background-color: #1a1a2e;
    color: #f8f8f2;
    padding: 15px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 15px 0;
    page-break-inside: avoid;
    line-height: 1.5;
}

pre code {
    background-color: transparent;
    padding: 0;
    color: #f8f8f2;
}

blockquote {
    border-left: 4px solid #e94560;
    margin: 20px 0;
    padding: 10px 20px;
    background-color: #f8f9fa;
    font-style: italic;
    color: #555;
}

ul, ol {
    margin: 15px 0;
    padding-left: 30px;
}

li {
    margin-bottom: 8px;
}

hr {
    border: none;
    border-top: 2px solid #eee;
    margin: 30px 0;
}

strong {
    font-weight: 600;
    color: #0f3460;
}

em {
    font-style: italic;
}

/* Executive Summary styling */
h2:first-of-type + p {
    font-size: 12pt;
    line-height: 1.8;
}

/* Table of Contents */
h2 + ul {
    background-color: #f8f9fa;
    padding: 20px 30px;
    border-radius: 8px;
    list-style-type: none;
}

h2 + ul li {
    margin-bottom: 10px;
}

/* Checkmarks */
li:has(input[type="checkbox"]) {
    list-style: none;
    margin-left: -20px;
}

/* Cover page styling for first h1 */
body > h1:first-of-type {
    text-align: center;
    font-size: 28pt;
    margin-top: 100px;
    border-bottom: none;
}

body > h1:first-of-type + h2 {
    text-align: center;
    border-bottom: none;
    color: #666;
    font-weight: 400;
    margin-top: 10px;
}

/* Appendix styling */
h2:contains("Appendix") {
    page-break-before: always;
}

/* Print optimizations */
@media print {
    body {
        font-size: 10pt;
    }
    
    pre {
        white-space: pre-wrap;
        word-wrap: break-word;
    }
    
    h1, h2, h3 {
        page-break-after: avoid;
    }
    
    table, pre, blockquote {
        page-break-inside: avoid;
    }
}
"""


def convert_md_to_html(md_content: str) -> str:
    """
    Convert Markdown content to HTML with syntax highlighting.
    
    Args:
        md_content: Markdown text content
        
    Returns:
        HTML string
    """
    # Convert markdown to HTML with extras
    html_content = markdown2.markdown(
        md_content,
        extras=[
            "fenced-code-blocks",
            "tables",
            "header-ids",
            "toc",
            "code-friendly",
            "cuddled-lists",
            "metadata",
            "strike",
            "task_list",
        ]
    )
    
    # Wrap in complete HTML document
    html_document = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Medical Telegram Warehouse - Final Report</title>
    </head>
    <body>
        {html_content}
    </body>
    </html>
    """
    
    return html_document


def convert_to_pdf(input_path: Path, output_path: Path) -> None:
    """
    Convert Markdown file to PDF.
    
    Args:
        input_path: Path to input Markdown file
        output_path: Path for output PDF file
    """
    print(f"Reading Markdown file: {input_path}")
    
    # Read markdown content
    with open(input_path, "r", encoding="utf-8") as f:
        md_content = f.read()
    
    print("Converting Markdown to HTML...")
    html_content = convert_md_to_html(md_content)
    
    # Save HTML for debugging (optional)
    html_path = output_path.with_suffix(".html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"HTML saved to: {html_path}")
    
    print("Generating PDF...")
    
    # Configure fonts
    font_config = FontConfiguration()
    
    # Generate PDF
    HTML(string=html_content).write_pdf(
        output_path,
        stylesheets=[CSS(string=CSS_STYLE, font_config=font_config)],
        font_config=font_config
    )
    
    print(f"✅ PDF generated successfully: {output_path}")
    print(f"   File size: {output_path.stat().st_size / 1024:.1f} KB")


def main():
    """Main function to run the conversion."""
    print("=" * 60)
    print("Markdown to PDF Converter")
    print("=" * 60)
    print()
    
    # Check if input file exists
    if not INPUT_FILE.exists():
        print(f"❌ Error: Input file not found: {INPUT_FILE}")
        sys.exit(1)
    
    # Create output directory if needed
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        convert_to_pdf(INPUT_FILE, OUTPUT_FILE)
        print()
        print("=" * 60)
        print(f"Report generated: {OUTPUT_FILE}")
        print("=" * 60)
    except Exception as e:
        print(f"❌ Error generating PDF: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure WeasyPrint dependencies are installed:")
        print("   - macOS: brew install pango cairo libffi")
        print("   - Ubuntu: apt-get install libpango-1.0-0 libcairo2")
        print("2. Try reinstalling: pip install --upgrade weasyprint")
        sys.exit(1)


if __name__ == "__main__":
    main()

