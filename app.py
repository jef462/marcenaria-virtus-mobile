from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parent / "vendas" / "app.py"), run_name="__main__")
