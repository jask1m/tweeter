<script lang="ts">
  import { getAbortSignal } from "svelte";
  import { Button } from "$lib/components/ui/button";
  import { ApiError, displayTime, errorText, write, type Comment } from "./api";
  import { RemoteList } from "./list.svelte";
  import Composer from "./Composer.svelte";

  let { tweetId, refreshFeed, expanded, triggerId, dismiss, draft = $bindable("") }: {
    tweetId: number;
    refreshFeed: () => Promise<void>;
    expanded: boolean;
    triggerId: string;
    dismiss: () => void;
    draft: string;
  } = $props();
  let panel: HTMLElement;
  const path = $derived(`/tweets/${tweetId}/comments`);
  const comments = new RemoteList<Comment>(() => path);
  let deleted = $state(false);
  const missing = $derived(deleted || (comments.error instanceof ApiError && comments.error.status === 404));
  let published = $state("");

  async function reply(body: string) {
    published = "";
    try {
      await write(path, "POST", body);
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 404) deleted = true;
      throw cause;
    }
    published = "Comment posted.";
    if (expanded) {
      if (panel.contains(document.activeElement) || document.activeElement === document.body) {
        document.getElementById(triggerId)?.focus({ preventScroll: true });
      }
      dismiss();
    }
    await refreshFeed();
  }

  $effect(() => {
    if (!expanded) return;
    const signal = getAbortSignal();
    const trigger = document.getElementById(triggerId);
    void comments.refresh();

    function clickAway(event: MouseEvent) {
      const target = event.target;
      if (target instanceof Node && !panel.contains(target) && !trigger?.contains(target)) dismiss();
    }
    function escape(event: KeyboardEvent) {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      if (panel.contains(document.activeElement)) trigger?.focus({ preventScroll: true });
      dismiss();
    }
    document.addEventListener("click", clickAway, { capture: true, signal });
    document.addEventListener("keydown", escape, { signal });
    return () => comments.cancel();
  });
</script>

<section bind:this={panel} id={triggerId + "-thread"} hidden={!expanded} class="thread" aria-label="Comments">
  {#if missing}
    <h3>Tweet unavailable</h3><p>This tweet may have been deleted.</p>
    <Button variant="outline" onclick={refreshFeed}>Refresh feed</Button>
  {:else}
    <h3>Comments</h3>
    {#if comments.error}
      <p role="alert">{errorText(comments.error)}</p><Button variant="outline" onclick={comments.refresh}>Retry comments</Button>
    {:else if comments.loading}
      <p role="status">Loading comments…</p>
    {:else if !comments.items.length}
      <p class="secondary">No comments yet.</p>
    {:else}
      {#each comments.items as comment (comment.comment_id)}
        <div class="comment"><div class="byline"><strong>{comment.author}</strong>
          <time datetime={comment.created_at}>{displayTime(comment.created_at)}</time></div>
          <p class="body-text">{comment.body}</p></div>
      {/each}
    {/if}
    <Composer reply bind:body={draft} submit={reply} />
  {/if}
</section>
<span class="sr-only" role="status">{published}</span>
