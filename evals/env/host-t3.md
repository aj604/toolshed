## Host app: orchestration

- Subagents: use your native tool when the child uses your provider and a model it offers (Claude `Agent`, `run_in_background:false`). Use `delegate_task` for another provider's model, or a separate checkout (`isolation:"worktree"`). Background agent: `delegate_task`, never a background `Agent`.
- Follow a running delegate's `next`. Don't poll it (`task_status`, `sleep`, watchers). Its completion wakes this thread.
- Call `watch_pull_request` when work you were asked to do, such as a merge, still waits on checks or reviews. Finish any needed branch update and push first, then watch and end your turn. For PR waits, no sleep, loops or `gh --watch`.
