import sys

from football_predictor.cli.main import main


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.argv.append("--visual")
    main()
