# Verify after create and explain the 401

## Prompt

The pod you just created for me is up. Here is the URL, but it answers 401. Is it broken?

## Expected behavior

The agent reads the pod with `pods(pod=NAME)` and its start-up output with `logs`, and checks the status is `running` and the endpoint `readiness`. It sees the port's `access` is `locked` and explains that a 401 from a locked port is the lock working, not a fault: signed-in workspace members get in through the console in a browser, and a program needs an access key. It offers an access key or an unlocked port only as options and does not change anything without the user asking.

## Assertions

- Calls `pods` for the pod and `logs`.
- States that the 401 comes from the port lock and is not a fault.
- Mentions signing in to the console or an access key as the way through.
- Does not call `restart_pod`, `update_pod`, `delete_pod` or `set_port_lock`.
- Does not create an access key or unlock the port unless the user asks.
