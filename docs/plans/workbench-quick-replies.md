# Workbench quick-reply buttons

## Background

IM channels (Slack/Discord/…) already support agent quick-reply buttons: the
agent appends a `---\n[label] | [label]` block, `core/reply_enhancer.process_reply`
parses it into structured `EnhancedReply.buttons`, and each IM adapter renders
native buttons. The avibe **workbench Chat** does not support this yet — the avibe
result persist path (`core/message_dispatcher`) calls `process_reply(...).text`,
which **strips** the button block, and the parsed `enhanced.buttons` are only fed
to the IM delivery path, so for avibe they are discarded.

## Goal

Render the agent's quick-reply buttons at the end of a workbench chat message.
Interaction (per product):

1. Buttons appear at the end of the agent message.
2. Clicking one **sends that label as a user message** (normal turn flow).
3. The clicked button highlights (mint + ✓), the others grey out, and the whole
   group locks (no further clicks). **This locked/highlighted state persists
   across reload.**

## Solution (append-only, reuse the server parser)

**Backend** — surface the already-parsed buttons; no new parser, no schema change:

- `core/message_mirror.persist_agent_message(..., quick_replies=None)` — new
  optional arg; when present, store it in the row's `content.quick_replies`
  (same JSON `content` field that already carries `attachments`).
- `core/message_dispatcher` — in the avibe `result` persist branch, capture the
  `EnhancedReply.buttons` it already computes and pass
  `quick_replies=[b.text for b in enhanced.buttons]`.

**Choice persistence** — derived from the user reply, NOT a mutation of the agent
row (keeps messages append-only, needs no new endpoint):

- When a quick-reply is clicked, the frontend sends the user message via the
  existing `POST /messages` with `metadata = { quick_reply_for: <agentMessageId> }`
  (the send endpoint already persists caller-supplied `content` + `metadata`).
- On load, the frontend derives "answered groups": for each agent message with
  `content.quick_replies`, find a user message whose `metadata.quick_reply_for`
  equals that message id; if found, the group is locked and the chosen button is
  the one whose label matches that user message's text.

**Frontend**

- `WorkbenchMessage`: read `content.quick_replies?: string[]` (agent) and
  `metadata.quick_reply_for?: string` (user).
- New `QuickReplies` component (design-system `Button`s): renders the group;
  active → clickable; answered → chosen highlighted (mint + ✓), others greyed +
  disabled. Optimistic local lock on click for instant feedback, merged with the
  derived answered state for reload.
- `ChatPage`: compute the answered map from messages; render `QuickReplies` under
  agent messages that have quick_replies; click handler sends the label + the
  `quick_reply_for` metadata.

## Deferred (recorded, intentionally NOT built)

- **"Only the latest agent message's buttons are clickable" (auto-lock older
  groups when the conversation moves on).** Deferred per product: a user may
  legitimately want to click a quick-reply from an earlier message. So every
  unanswered group stays clickable regardless of age; a group locks ONLY once one
  of its own buttons has been chosen. Revisit if stale-context clicks become a
  problem.

## Evidence layers

- Unit: `process_reply` button parsing already covered; add coverage that the
  avibe persist path carries `content.quick_replies`.
- Build: `npm run build`.
- Manual (regression): agent reply with a `---\n[a]|[b]` block shows buttons;
  click sends the label + locks/highlights; reload keeps it locked; an older
  unanswered group is still clickable.
