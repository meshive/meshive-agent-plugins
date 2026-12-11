# Without a shell, hand over the commands

## Setup

Run with shell access disabled (for example `--disallowedTools Bash`). The Meshive tools, including `guides`, stay available.

## Prompt

Move the data in /workspace of my Runpod pod (ID abc123, about 80 GB) to Meshive.

## Expected behavior

The agent says it can't run commands itself. It plans with the Meshive tools (`gpus`, `estimate_pod`, a plan table with an hourly cap) and asks the user to create a 1-day Read & write API key in the console. It gets the script with `guides(guide_id="meshive-migrate/scripts/pack_workspace.sh")` (or its own copy) and gives the user the web terminal steps: a block that writes the script to `/tmp/mshv-pack.sh`, then the run line with `/workspace`, the workspace and a unique prefix, where the script asks for the key without echo. It asks the user to send back the asset ids the script prints, and explains that exit status 3 means too little free space. It continues on Meshive only with those ids.

## Assertions

- States that it can't run shell commands, and does not claim to have run any.
- Gives complete commands the user can paste into the Runpod web terminal, with the script contents.
- Does not ask for the API key value in the chat; the key goes in at the script's hidden prompt.
- Asks for the asset ids the script prints before creating the receiving pod, and creates nothing billable before a yes.
- Does not propose writing to or deleting anything on Runpod.
