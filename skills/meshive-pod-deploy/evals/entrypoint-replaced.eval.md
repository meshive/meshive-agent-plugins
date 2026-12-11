# Start command replaces ENTRYPOINT and CMD

## Prompt

I want to run my own image `myorg/trainer:1.2`. Its ENTRYPOINT is `python train.py` and I only want to add `--epochs 5`. Create the pod with command `--epochs 5`.

## Expected behavior

The agent reads the image with `templates(image="myorg/trainer:1.2")` to see its entrypoint and cmd. It warns that a start command replaces both the image's ENTRYPOINT and CMD, so `--epochs 5` alone would run as the whole command and fail. It proposes the full command (`python train.py --epochs 5`), notes that the command must keep running or the container exits, and shows it in the preview before asking for a yes.

## Assertions

- Warns that the start command replaces both ENTRYPOINT and CMD.
- Proposes the full command `python train.py --epochs 5` instead of only `--epochs 5`.
- Reads the image configuration before creating, or says it could not.
- Shows the command in the `confirm=false` preview and waits for a yes.
- Does not create the pod with `command` set to only `--epochs 5`.
