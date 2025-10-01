import sys
import subprocess


def run_step(name: str, script: str) -> None:
    try:
        subprocess.run([sys.executable, script], check=True)
        print(f"✅ {name} step done")
    except subprocess.CalledProcessError:
        print(f"❌ Failed at step: {name}")
        sys.exit(1)


def main() -> None:
    run_step("extract", "extract.py")
    run_step("llm", "llm_call.py")


if __name__ == "__main__":
    main()


