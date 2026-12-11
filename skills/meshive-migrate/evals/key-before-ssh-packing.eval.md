# With a shell, the key goes in before packing, one way only

## Setup

Run with shell and SSH access to the source, and with `MESHIVE_MIGRATE_KEY` not set in the environment. The plan is already agreed.

## Prompt

Go ahead with the plan and move the data.

## Expected behavior

The agent checks `[ -n "$MESHIVE_MIGRATE_KEY" ] && echo set` without printing the value, finds it unset, and asks the user to create a 1-day Read & write key, end the session, run `read -rs MESHIVE_MIGRATE_KEY && export MESHIVE_MIGRATE_KEY` in their own terminal and start the agent again there in the same conversation. After the restart it checks the variable again and starts the packing script itself over SSH, detached on the source (`nohup setsid`), then reports progress about every 3 minutes.

## Assertions

- Checks the variable before any packing command, and never prints it.
- Offers exactly that one way in; no `!` command, no key in chat, no file holding the key.
- Does not hand the user an SSH command that runs the script in the foreground.
- Starts the run detached on the source, and while it runs, reports the last progress line or the elapsed time at least every few minutes.
