<!-- Template: a request from Video production (functions VP28 request_script_revision and VP29 request_kit_change, plan/production/video-production.md). The producer copies the part below the line to content/<season_id>/requests/script-r<n>.md (to the Story writer) or kit-r<n>.md (to the builder, as a new build order). A request says what is wrong and what would make it possible; it never rewrites the other function's page. -->

---

# Request <script-r<n> | kit-r<n>>: season <season_id>

```json
{
  "type": "request",
  "kind": "<script | kit>",
  "id": "<season_id>",
  "n": <n>,
  "script_revision": "<the script's revision letter now>",
  "episodes": [<the episodes it is about>],
  "from": "<the function that found it: VP10 storyboard | VP14 block_scene | VP16 approve_blocking | VP23 report_piece | the owner's review>",
  "date": "<YYYY-MM-DD>",
  "answer": null
}
```

## What is wrong
<Which episode and beat (or which thing of the kit); what cannot be made, cannot be seen, or is missing. With the evidence: the sheet, the claim, the number.>

## What would make it possible
<For a script request: what production can show in that second (the Story writer decides the words). For a kit request: what the thing must show, and its size.>

## Answer
<Filled when it is answered: the script's new revision letter and its revision note; or the build order that answers it. Set "answer" in the header: the order's path, or a list of paths when several orders answer it: `["content/<season_id>/build/order-<lot>.md", "…"]`. (A script request needs nothing typed here: the lock writes which request it answers.) While it waits for somebody's word, say whose ("waits for the owner's go"): the main program's view names the request until it is answered. What this season does not mend any more: "waits for the next season's build": the view of that season names it, from its breakdown on. What nobody will mend: "dropped: <why>".>
