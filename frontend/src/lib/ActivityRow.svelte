<script lang="ts">
  import { tick } from "svelte";
  import { Heart, MessageCircle, Pencil, Repeat2, Trash2 } from "@lucide/svelte";
  import { Button } from "$lib/components/ui/button";
  import * as Dialog from "$lib/components/ui/alert-dialog";
  import { displayTime, type Activity } from "./api";
  import Composer from "./Composer.svelte";
  import CommentThread from "./CommentThread.svelte";
  import UserAvatar from "./UserAvatar.svelte";

  let { item, own, busy, expanded, setExpanded, change, refreshFeed, editor = $bindable(), saveEdit }: {
    item: Activity; own: boolean; busy: boolean; expanded: boolean;
    setExpanded: (open: boolean) => void;
    change: (action: "like" | "retweet" | "delete") => Promise<void>;
    refreshFeed: () => Promise<void>;
    editor: string | null; saveEdit: (body: string) => Promise<void>;
  } = $props();
  let deleteOpen = $state(false);
  let keepButton = $state<HTMLButtonElement | null>(null);
  let draft = $state("");
  const retainThread = $derived(expanded || draft.length > 0);
  const likeLabel = $derived(item.has_liked ? "Unlike" : "Like");
  const retweetLabel = $derived(item.has_retweeted ? "Undo retweet" : "Retweet");
  const triggerId = $props.id();
  let editBody = $state("");

  function startEdit() {
    editBody = item.body;
    editor = triggerId;
  }

  async function closeEdit() {
    if (editor !== triggerId) return;
    editor = null;
    await tick();
    document.getElementById(triggerId + "-edit")?.focus({ preventScroll: true });
  }

  async function submitEdit(body: string) {
    await saveEdit(body);
    await closeEdit();
  }
</script>

<article class="post" aria-label={'Tweet by ' + item.author}>
  {#if item.activity_type === "retweet"}
    <div class="reshare"><Repeat2 size={15} />{item.retweeted_by} retweeted</div>
  {/if}
  <div class="post-row">
    <UserAvatar id={item.author_id} name={item.author} />
    <div class="post-body">
      <div class="byline">
        <strong>{item.author}</strong>
        <time datetime={item.activity_at} title={new Date(item.activity_at).toLocaleString()}>{displayTime(item.activity_at)}</time>
        {#if own}
          <Button id={triggerId + "-edit"} variant="ghost" size="icon-sm" class="ml-auto text-muted-foreground" disabled={busy || editor === triggerId} aria-label="Edit tweet" title="Edit tweet" onclick={startEdit}>
            <Pencil size={16} />
          </Button>
          <Dialog.Root bind:open={deleteOpen}>
            <Dialog.Trigger class="delete-trigger" disabled={busy} aria-label="Delete tweet" title="Delete tweet"><Trash2 size={16} /></Dialog.Trigger>
            <Dialog.Content class="confirm-dialog" onOpenAutoFocus={(event) => {
              if (keepButton) {
                event.preventDefault();
                keepButton.focus();
              }
            }}>
              <Dialog.Header>
                <Trash2 class="text-destructive" size={21} />
                <Dialog.Title>Delete this tweet?</Dialog.Title>
                <Dialog.Description>Its comments, likes, and retweets will also be removed.</Dialog.Description>
              </Dialog.Header>
              <Dialog.Footer>
                <Dialog.Cancel bind:ref={keepButton}>Keep tweet</Dialog.Cancel>
                <Button class="danger-button" onclick={() => { deleteOpen = false; void change("delete"); }}>Delete tweet</Button>
              </Dialog.Footer>
            </Dialog.Content>
          </Dialog.Root>
        {/if}
      </div>
      {#if own && editor === triggerId}
        <Composer bind:body={editBody} cancelEdit={closeEdit} submit={submitEdit} disabled={busy} />
      {:else}
        <p class="body-text">{item.body}</p>
      {/if}
      <div class="actions">
        <Button id={triggerId} variant="ghost" class="action" aria-label={'Comments (' + item.comment_count + ')'} title="Comments"
          aria-expanded={expanded} aria-controls={retainThread ? triggerId + "-thread" : undefined} onclick={() => setExpanded(!expanded)}>
          <MessageCircle /> {item.comment_count}
        </Button>
        <Button variant="ghost" class="action" disabled={busy} aria-label={retweetLabel} title={retweetLabel} aria-pressed={item.has_retweeted} onclick={() => change("retweet")}>
          <Repeat2 /> {item.retweet_count}
        </Button>
        <Button variant="ghost" class="action" disabled={busy} aria-label={likeLabel} title={likeLabel} aria-pressed={item.has_liked} onclick={() => change("like")}>
          <Heart fill={item.has_liked ? "currentColor" : "none"} /> {item.like_count}
        </Button>
      </div>
      {#if retainThread}
        <CommentThread tweetId={item.tweet_id} {refreshFeed} {expanded} {triggerId} bind:draft dismiss={() => setExpanded(false)} />
      {/if}
    </div>
  </div>
</article>
