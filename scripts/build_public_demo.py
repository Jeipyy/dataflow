"""Build the static demo from the three bundled CSVs, without starting Flask or SQL."""

import json
from dataclasses import asdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from dataflow.etl.pipeline import process_sales_csv

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist/dataflow"
SHARED = (
    "mark.svg",
    "css/styles.css",
    "css/dashboard.css",
    "js/theme.js",
    "js/navigation.js",
    "js/charts.js",
    "js/metrics.js",
    "vendor/chart.js",
    "vendor/chart-LICENSE.md",
    "vendor/inter.woff2",
    "vendor/inter-LICENSE.txt",
)
STATIC = (
    "app.js",
    "analytics.js",
    "dashboard.js",
    "ui.js",
    "demo.css",
    "sales.js",
    "export.js",
    "session.js",
    "imports.js",
)
EXAMPLES = {
    "sample": "Ventas de ejemplo",
    "invalid": "Archivo con incidencias",
    "demo": "Dataset de demostración",
}


def datasets():
    """Keep the pipeline's accepted records, diagnostics and exact CLP totals."""
    examples = {}
    for key, title in EXAMPLES.items():
        result = process_sales_csv(ROOT / f"data/sample/sales_{key}.csv")
        examples[key] = {"title": title, **asdict(result)}
    return examples


def resources():
    examples = datasets()
    env = Environment(
        loader=FileSystemLoader([ROOT / "demo/templates", ROOT / "dataflow/templates"]),
        autoescape=True,
        undefined=StrictUndefined,
    )
    yield "index.html", env.get_template("index.html").render(examples=examples).encode()
    for name in SHARED:
        path = ROOT / "dataflow/static" / name
        yield f"static/{name}", path.read_bytes() if path.suffix == ".woff2" else text_bytes(path)
    for name in STATIC:
        yield f"static/{name}", text_bytes(ROOT / "demo/static" / name)
    # Dates and Decimal averages become strings. Integer fields remain JSON numbers.
    yield (
        "examples.json",
        json.dumps(examples, ensure_ascii=False, default=str, separators=(",", ":")).encode(),
    )
    for example in examples.values():
        name = example["filename"]
        yield f"data/{name}", text_bytes(ROOT / "data/sample" / name)


def text_bytes(path):
    """Normalize checkout line endings for reproducible Windows/Linux builds."""
    return path.read_text(encoding="utf-8").encode()


def build(output=OUTPUT):
    files = dict(resources())
    if output.is_symlink() or output.resolve() != output.absolute():
        raise ValueError("El destino debe ser un directorio normal.")
    for path in output.rglob("*"):
        if path.is_symlink() or (
            not path.is_dir() and path.relative_to(output).as_posix() not in files
        ):
            raise ValueError(f"Archivo inesperado en la carpeta de salida: {path.name}")
    for name, content in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return output


if __name__ == "__main__":
    print(f"Generado en {build()}")
