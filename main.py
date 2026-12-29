#!/usr/bin/env python3
import os
import json
import pathlib

def main():
    script_dir = pathlib.Path(__file__).parent.resolve()
    src_json = script_dir / "PREDICTED.json"
    
    output_dir_env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    output_dir = pathlib.Path(output_dir_env) if output_dir_env else pathlib.Path("/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if src_json.exists():
        try:
            with open(src_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                handle = data.get("handle") or data.get("username") or data.get("name")
                if handle:
                    print(f"handle: {handle}")
        except Exception:
            pass
        dst_json = output_dir / "PREDICTED.json"
        dst_json.write_bytes(src_json.read_bytes())
    else:
        # If source PREDICTED.json does not exist beside main.py, check if it's anywhere in current dir or output
        pass

if __name__ == "__main__":
    main()
