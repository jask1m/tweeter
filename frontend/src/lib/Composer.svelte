<script lang="ts">
  import { onMount } from "svelte";
  import { Send } from "@lucide/svelte";
  import { Button } from "$lib/components/ui/button";
  import { Textarea } from "$lib/components/ui/textarea";
  import { errorText, type User } from "./api";
  import UserAvatar from "./UserAvatar.svelte";

  let { reply = false, user, submit, cancelEdit, disabled = false, body = $bindable("") }: {
    cancelEdit?: () => void; disabled?: boolean;
    body?: string; reply?: boolean; user?: User; submit: (body: string) => Promise<void>;
  } = $props();
  const id = $props.id();
  const compact = $derived(reply || Boolean(cancelEdit));
  let input: HTMLTextAreaElement | null = $state(null);
  onMount(() => { if (cancelEdit) input?.focus(); });
  let sending = $state(false);
  let error = $state("");
  const length = $derived([...body].length);
  const validation = $derived.by(() => {
    if (length > 500) return `Remove ${length - 500} characters to continue.`;
    if (length > 0 && !body.trim()) return "Enter some text to continue.";
    return "";
  });
  const canSend = $derived(!disabled && !sending && length > 0 && !validation);

  async function send(event: SubmitEvent) {
    event.preventDefault();
    if (!canSend) return;
    sending = true;
    error = "";
    try {
      await submit(body);
      body = "";
    } catch (cause) {
      error = errorText(cause) + " Your draft is still here.";
    } finally {
      sending = false;
    }
  }
</script>

<form class:composer={!compact} class:reply={compact} onsubmit={send}>
  <div class="compose-row">
    {#if !compact && user}<UserAvatar id={user.user_id} name={user.name} />{/if}
    <Textarea bind:ref={input} id={compact ? undefined : "tweet-body"} aria-label={cancelEdit ? "Edit tweet text" : reply ? "Comment text" : "Tweet text"}
      aria-describedby={id + "-counter " + id + "-error"} aria-invalid={Boolean(validation)}
      bind:value={body} readonly={sending} placeholder={reply ? "Write a comment…" : "What’s happening?"}
      class={compact ? "reply-input" : "tweet-input"} />
  </div>
  <div id={id + "-error"} class="error-text" aria-live="polite">{validation || error}</div>
  <div class="compose-foot">
    <span class="counter" id={id + "-counter"}>{length} / 500</span>
    {#if cancelEdit}
      <Button type="button" variant="ghost" disabled={sending} onclick={cancelEdit}>Cancel</Button>
    {/if}
    <Button type="submit" disabled={!canSend}>
      {#if !compact}<Send aria-hidden="true" />{/if}
      {#if cancelEdit}{sending ? "Saving…" : "Save changes"}
      {:else}{sending ? "Sending…" : reply ? "Reply" : error ? "Retry post" : "Post tweet"}{/if}
    </Button>
  </div>
</form>
