# Roadmap: todo

> Generated with `docket docs roadmap`.

```mermaid
graph TD
  subgraph BUG
    BUG_6["BUG-6<br/>Key Removal Checks Usage<br/>Outside the Lock<br/>p4 todo"]
    BUG_7["BUG-7<br/>Investigate FEAT-22's<br/>Title<br/>p2 todo"]
  end
  subgraph FEAT
    FEAT_6["FEAT-6<br/>Templates for Tickets<br/>per Key<br/>p3 todo"]
    FEAT_8["FEAT-8<br/>Host Flag<br/>p4 todo"]
    FEAT_12["FEAT-12<br/>Per Key Ticket Board<br/>View<br/>p2 todo"]
    FEAT_21["FEAT-21<br/>Add Docs CLI Commands to<br/>the MCP<br/>p1 todo"]
    FEAT_22["FEAT-22<br/>Add a Won't Do Option<br/>for Status<br/>p2 todo"]
    FEAT_23["FEAT-23<br/>Open Command<br/>p1 todo"]
    FEAT_24["FEAT-24<br/>Terminal Diagram<br/>Rendering<br/>p2 todo"]
    FEAT_25["FEAT-25<br/>Automatic Document<br/>Generation Settings<br/>p2 todo"]
  end
  FEAT_6 --> FEAT_12
  classDef todoP1 fill:#495057,color:#fff,stroke:#ff922b,stroke-width:3px
  classDef todoP2 fill:#495057,color:#fff,stroke:#ffd43b,stroke-width:2px
  classDef todoP3 fill:#495057,color:#fff,stroke:#adb5bd,stroke-width:2px
  classDef todoP4 fill:#495057,color:#fff,stroke:#6c757d,stroke-width:1px
  class FEAT_21,FEAT_23 todoP1
  class BUG_7,FEAT_12,FEAT_22,FEAT_24,FEAT_25 todoP2
  class FEAT_6 todoP3
  class BUG_6,FEAT_8 todoP4
```

## Legend

| Shape | Status |
|---|---|
| `[ ]` | todo, not started |
| `{ }` | wip, in flight |
| `( )` | done |

Arrows indicate required order of operations.

Each node's border represents its priority. Heaviest is higher priority.
