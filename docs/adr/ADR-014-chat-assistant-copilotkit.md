---
id: ADR-014
title: Chat assistant later with CopilotKit (self-hosted runtime + FastAPI agent)
type: adr
status: Proposed            # deferred: decide when the chat feature has a CR and a registry row
date: 2026-11-02
deciders: [Tech Lead]
supersedes: —
related: [ADR-008, NFR-02, NFR-05, NFR-06, X14]
updated: 2026-11-02
---

# ADR-014 Chat assistant later with CopilotKit (self-hosted runtime + FastAPI agent)

> CY (Nov 2, 2026): "may use CopilotKit to build a chatbot later". This records the shape so ADR-008 does not block it. It is **not** a feature yet: a chat assistant is not in the PRD or the Feature registry, so it starts with a change request (`docs/changes/CR-0xx-…`) and a registry row before any build.

## Context

- CopilotKit's React components talk to a **CopilotKit runtime** (Node). A Python agent behind FastAPI speaks the AG-UI protocol; the browser cannot call it directly, so the runtime forwards to it (an `HttpAgent`).
- The frontend is a static export (ADR-008), so there is no Next.js server to host the runtime.
- Chat must stream (Lambda Web Adapter streaming for FastAPI; Node Lambdas stream natively), mask learner text before every model call (NFR-05), resist prompt injection (X14) and count against the AI budget (NFR-06).
- CopilotKit's open-source runtime is self-hostable; the hosted Copilot Cloud is a paid option.

## Options

| Option | Pros | Cons | Cost / effort |
| --- | --- | --- | --- |
| (a) Small Node Lambda running the self-hosted CopilotKit runtime at `/api/copilotkit`, forwarding to a FastAPI AG-UI endpoint in the existing API | Pages stay static; agent logic, masking and budget stay in Python | One more Lambda and a Node dependency set | Free tier |
| (b) Move the frontend to full Next.js on Lambda (OpenNext) and host the runtime as a Route Handler | Matches CopilotKit's Next.js examples | Every page view becomes a Lambda call; supersedes part of ADR-008 | Free tier, more ops |
| (c) Build chat without CopilotKit (own SSE endpoint in FastAPI, own React chat UI) | No runtime hop | Rebuilds what CopilotKit gives (tool calls, shared state, generative UI) | Medium effort |
| (d) Copilot Cloud | No runtime to run | Paid plan; learner text leaves our stack | Paid |

## Decision

Lean (a) when the chat CR is approved. Until then, keep three things true so it stays cheap to add: FastAPI routes are async and streaming-capable; masking and the budget guard are services any route can call; the proxy Worker forwards `/api/copilotkit` like any other `/api` path.

## Consequences

- **Good:** no frontend rewrite to add chat; one place (Python) for prompts, masking and cost.
- **Bad:** an extra hop (browser → runtime → FastAPI) adds latency to each chat turn; two runtimes to keep pinned.
- **Follow-ups:** CR for the feature; threat model for tool calls; eval set for chat answers; pin CopilotKit packages per `pin-versions`.

## Revisit when

The chat CR is approved, or CopilotKit's React client can call an AG-UI endpoint without the Node runtime.

## Sources

- CopilotKit with a Python agent (Node runtime required): https://docs.langchain.com/oss/langchain/frontend/integrations/copilotkit
- Lambda Web Adapter FastAPI streaming example: https://github.com/awslabs/aws-lambda-web-adapter/blob/main/examples/fastapi-response-streaming

## Change log

| Date | Change |
| --- | --- |
| 2026-11-02 | Proposed (deferred until a chat CR exists) |
