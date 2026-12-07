<script lang="ts">
  import { Send } from "@lucide/svelte";
  import { Button } from "$lib/components/ui/button";
  import { Textarea } from "$lib/components/ui/textarea";
  import { errorText, type User } from "./api";
  import UserAvatar from "./UserAvatar.svelte";

  let { reply = false, user, submit, body = $bindable("") }: {
    body?: string; reply?: boolean; user?: User; submit: (body: string) => Promise<void>;
  } = $props();
  const id = $props.id();
  let sending = $state(false);
  let error = $state("");
  const length = $derived([...body].length);
  const validation = $derived.by(() => {
    if (length > 500) return `Remove ${length - 500} characters to continue.`;
    if (length > 0 && !body.trim()) return "Enter some text to continue.";
    return "";
  });
  const canSend = $derived(!sending && length > 0 && !validation);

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

<form class:composer={!reply} class:reply onsubmit={send}>
  <div class="compose-row">
    {#if !reply && user}<UserAvatar id={user.user_id} name={user.name} />{/if}
    <Textarea id={reply ? undefined : "tweet-body"} aria-label={reply ? "Comment text" : "Tweet text"}
      aria-describedby={id + "-counter " + id + "-error"} aria-invalid={Boolean(validation)}
      bind:value={body} readonly={sending} placeholder={reply ? "Write a comment…" : "What’s happening?"}
      class={reply ? "reply-input" : "tweet-input"} />
  </div>
  <div id={id + "-error"} class="error-text" aria-live="polite">{validation || error}</div>
  <div class="compose-foot">
    <span class="counter" id={id + "-counter"}>{length} / 500</span>
    <Button type="submit" disabled={!canSend}>
      {#if !reply}<Send aria-hidden="true" />{/if}
      {sending ? "Sending…" : reply ? "Reply" : error ? "Retry post" : "Post tweet"}
    </Button>
  </div>
</form>
