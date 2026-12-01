---
id: FEAT-22
title: Add a Won't Do Option for Status
status: done
priority: 2
requires: []
metadata: {}
---

# Add a Won't Do Option for Status

Sometimes tickets for whatever reason do not get completed and marking them as `status: done` does not sufficiently describe why this has occurred.

Currently, the best method to handle this is to mark the ticket as `status: done` and add a block of text to the top of the ticket's body.

This ticket will add a new `status` option of `wont_do` that indicates that a ticket was closed without it being completed.
Tickets closed this way will still live within the `.../done/` directory, but are programmatically identifiable as different than `status: done` tickets.

Existing ticket conversion to the new `wont_do` status *is not* a concern of this ticket as the situation for that is dependent on the structure of the external repo that's using Docket.
However, we should establish a defined way for indicating the reason as to why the the ticket was closed as `wont_do` and include that defined method withing the `docs/tickets/CLAUDE.md` template.

This method could be the already popular top of the page code block like:

```markdown
# Title Still Here

> **Closed as Won't Do**
>
> Something about why the ticket was closed as Won't Do at this time... etc etc...

Body still here
```

Or something else if we come up with something like adding it to `metadata` or as a new headmatter key:value pair.
