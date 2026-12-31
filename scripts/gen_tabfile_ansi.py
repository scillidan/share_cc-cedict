# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
# Usage: uv run scripts/gen_tabfile_ansi.py <input_file> <output_file>

import sys


def convert(input_file, output_file):
    try:
        with (
            open(input_file, "r", encoding="utf-8", newline="") as infile,
            open(output_file, "w", encoding="utf-8", newline="") as outfile,
        ):
            for line in infile:
                modified_line = line.replace("<br>", r"\n")
                outfile.write(modified_line)
        return True
    except (OSError, UnicodeError) as e:
        print(f"Error: {e}")
        return False


def main():
    if len(sys.argv) != 3:
        print(f"Usage: uv run {sys.argv[0]} <input_file> <output_file>")
        sys.exit(1)
    input_file = sys.argv[1]
    output_file = sys.argv[2]

    if convert(input_file, output_file):
        print(f"Conversion completed: {input_file} to {output_file}")
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
