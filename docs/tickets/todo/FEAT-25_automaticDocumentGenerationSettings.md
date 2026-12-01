---
id: FEAT-25
title: Automatic Document Generation Settings
status: todo
priority: 2
requires: []
metadata: {}
---

# Automatic Document Generation Settings

Allow a user to specify basic triggers in the `.docket.toml` that occur when a specific command or action occurs in Docket in a repo.

This initial implementation will be used to provide two functions but should be built flexibly:

* When a specific event occurs, run a user provided terminal command.
    * Use Case: Creating a `Created <Ticket_ID>` commit after running `docket new ...` (taking into account `--edit` mode if done after FEAT-23).
* When a specific event occurs, generating documentation items.
    * Use Case: Creating a ticket, moving one to in-progress, or completing one runs a variant of the `docket docs roadmap ...` command.

Multiple commands can be attached to one delegate trigger.
