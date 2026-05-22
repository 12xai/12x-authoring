"""12X Authoring Studio — main CLI entry point."""

import argparse
import json
import os
import sys

# Ensure the engine root is on the path regardless of where this is called from
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def parse_args():
    parser = argparse.ArgumentParser(
        description="12X Authoring Studio — AI-powered book generation engine"
    )

    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("--song", help="Single song title")
    input_group.add_argument(
        "--songs", help="Comma-separated list of song titles (anthology)"
    )
    input_group.add_argument("--topic", help="Topic or theme (non-song formats)")

    parser.add_argument("--artist", help="Artist or songwriter name")
    parser.add_argument(
        "--format",
        choices=["gift", "trade", "anthology", "novella", "framework"],
        help="Override format routing (default: auto-detected)",
    )
    parser.add_argument(
        "--type",
        dest="book_type",
        choices=["anthology"],
        help="Book type (for multi-song input)",
    )
    parser.add_argument(
        "--phase",
        choices=["research-only", "generate-only", "format-only", "full"],
        default="full",
        help="Run only a specific pipeline phase (default: full)",
    )
    parser.add_argument(
        "--research-file",
        help="Path to existing research JSON (used with --phase generate-only)",
    )

    return parser.parse_args()


def run_research_phase(song: str, artist: str) -> dict:
    from research.chatgpt_research import run_research
    from research.schemas import commercial_score_total, effective_score, format_routing_recommendation

    data = run_research(song, artist)

    total = commercial_score_total(data)
    score = effective_score(data)
    recommendation = format_routing_recommendation(data)

    print(f"\n{'='*60}")
    print(f"RESEARCH COMPLETE: \"{data['song']}\" — {data['artist']}")
    print(f"{'='*60}")
    print(f"  origin_story:       {len(data['origin_story'].split())} words")
    print(f"  thomas_70_thread:   {len(data['thomas_70_thread'].split())} words")
    print(f"  commercial_score:   {total}/32 raw  ({score}/100)  →  {recommendation.upper()}")
    print(f"{'='*60}\n")

    return data


def save_research(data: dict, output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    safe_song = data["song"].replace(" ", "_").replace("/", "-")
    safe_artist = data["artist"].replace(" ", "_").replace("/", "-")
    filename = f"{safe_song}_{safe_artist}_research.json"
    path = os.path.join(output_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def main():
    args = parse_args()

    # Validate required inputs
    if not args.song and not args.songs and not args.topic:
        print("Error: provide --song, --songs, or --topic", file=sys.stderr)
        sys.exit(1)

    if (args.song or args.songs) and not args.artist:
        print("Error: --artist is required with --song or --songs", file=sys.stderr)
        sys.exit(1)

    # Load config — reads .env and validates keys are present
    try:
        import config as cfg
    except EnvironmentError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    # --- Phase: research-only ---
    if args.phase == "research-only":
        song = args.song
        artist = args.artist
        data = run_research_phase(song, artist)
        path = save_research(data, cfg.OUTPUT_DIR)
        print(f"Research saved to: {path}")
        print("\nFull JSON:\n")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0)

    # --- Phase: generate-only ---
    if args.phase == "generate-only":
        if args.research_file:
            with open(args.research_file, encoding="utf-8") as f:
                research_data = json.load(f)
        else:
            # Look for existing research file in output dir
            if args.song and args.artist:
                safe_song = args.song.replace(" ", "_").replace("/", "-")
                safe_artist = args.artist.replace(" ", "_").replace("/", "-")
                research_path = os.path.join(
                    cfg.OUTPUT_DIR, f"{safe_song}_{safe_artist}_research.json"
                )
                if os.path.exists(research_path):
                    with open(research_path, encoding="utf-8") as f:
                        research_data = json.load(f)
                else:
                    print(
                        f"No research file found at {research_path}. "
                        "Run --phase research-only first, or pass --research-file.",
                        file=sys.stderr,
                    )
                    sys.exit(1)
            else:
                print(
                    "Error: --phase generate-only requires --song/--artist or --research-file",
                    file=sys.stderr,
                )
                sys.exit(1)

        print("Layer 2 (generate-only) is not yet built. Pass Layer 1 first.")
        sys.exit(0)

    # --- Phase: full ---
    if args.phase == "full":
        print("Full pipeline not yet available. Build and pass each layer in sequence.")
        sys.exit(0)


if __name__ == "__main__":
    main()
