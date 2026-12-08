<script lang="ts">
  import { onMount } from "svelte";
  import { SvelteSet } from "svelte/reactivity";
  import { Feather, Users, CloudOff } from "@lucide/svelte";
  import { Button } from "$lib/components/ui/button";
  import { Skeleton } from "$lib/components/ui/skeleton";
  import { activityKey, errorText, write, type Activity, type User, ApiError } from "$lib/api";
  import { RemoteList } from "$lib/list.svelte";
  import UserAvatar from "$lib/UserAvatar.svelte";
  import Composer from "$lib/Composer.svelte";
  import ActivityRow from "$lib/ActivityRow.svelte";

  const feed = new RemoteList<Activity>(() => "/feed");
  const people = new RemoteList<User>(() => "/users");
  // The API returns the acting demo account first.
  const me = $derived(people.items[0]);
  const pendingTweets = new SvelteSet<number>();
  const pendingUsers = new SvelteSet<number>();
  const myTimeline = window.location.pathname.replace(/\/$/, "") === "/me";
  let showPeople = $state(false);
  const visibleItems = $derived(myTimeline
    ? feed.items.filter((item) => (item.activity_type === "retweet" ? item.retweeted_by_id : item.author_id) === me?.user_id)
    : feed.items);
  let thread = $state<string | null>(null);
  let editor = $state<string | null>(null);
  let notice = $state("");
  let tweetError = $state("");
  let followError = $state("");
  const today = new Date().toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });

  onMount(() => {
    void feed.refresh();
    void people.refresh();
    return () => {
      feed.cancel();
      people.cancel();
    };
  });

  async function publish(body: string) {
    await write("/tweets", "POST", body);
    notice = "Tweet published.";
    await feed.refresh();
  }

  async function editTweet(id: number, body: string) {
    pendingTweets.add(id);
    try {
      await write("/tweets/" + id, "PUT", body);
      feed.items = feed.items.map((entry) => entry.tweet_id === id ? { ...entry, body } : entry);
      notice = "Tweet updated.";
      await feed.refresh();
    } finally {
      pendingTweets.delete(id);
    }
  }

  async function changeTweet(item: Activity, action: "like" | "retweet" | "delete") {
    const id = item.tweet_id;
    if (pendingTweets.has(id)) return;
    pendingTweets.add(id);
    tweetError = "";
    notice = "";
    try {
      const base = "/tweets/" + id;
      if (action === "delete") {
        await write(base, "DELETE");
        notice = "Tweet deleted.";
        document.getElementById("tweet-body")?.focus({preventScroll: true});
      } else {
        const active = action === "like" ? item.has_liked : item.has_retweeted;
        await write(base + "/" + action, active ? "DELETE" : "PUT");
        if (action === "like") notice = active ? "Like removed." : "Tweet liked.";
        else notice = active ? "Retweet removed." : "Retweeted.";
      }
      await feed.refresh();
    } catch (cause) {
      tweetError = errorText(cause);
      if (cause instanceof ApiError && cause.status === 404) await feed.refresh();
    } finally { pendingTweets.delete(id); }
  }

  async function follow(user: User) {
    if (pendingUsers.has(user.user_id)) return;
    pendingUsers.add(user.user_id);
    followError = "";
    try {
      await write(`/users/${user.user_id}/follow`, user.is_following ? "DELETE" : "PUT");
      await people.refresh();
    } catch (cause) { followError = errorText(cause); }
    finally { pendingUsers.delete(user.user_id); }
  }
</script>

<header class="mast"><div class="shell mast-inner">
  <div class="brand"><span class="mark"><Feather size={23} /></span>Tweeter</div>
  {#if me}
    <div class="session"><UserAvatar id={me.user_id} name={me.name} small />
      <span>{me.name}</span>
    </div>
  {/if}
</div></header>

<div class="shell">
  <nav class="view-nav" aria-label="Tweeter views">
    <Button href="/" variant={!myTimeline && !showPeople ? "secondary" : "ghost"} aria-current={!myTimeline && !showPeople ? "page" : undefined}>Home Feed</Button>
    <Button href="/me" variant={myTimeline && !showPeople ? "secondary" : "ghost"} aria-current={myTimeline && !showPeople ? "page" : undefined}>Me</Button>
    <Button class="people-tab" variant={showPeople ? "secondary" : "ghost"} aria-pressed={showPeople} onclick={() => showPeople = true}>People</Button>
  </nav>
  <div class="layout" data-page={showPeople ? "people" : "feed"}>
    <main class="feed">
      <div class="titleline"><h1>{myTimeline ? "My activity" : "Home Feed"}</h1><span class="date">{today}</span></div>
      <Composer user={me} submit={publish} />
      <div role="status" class:notice={notice !== ""}>{notice}</div>
      {#if tweetError}<p class="error-text" role="alert">{tweetError}</p>{/if}
      <h2 class="stream-head">{myTimeline ? "My tweets and retweets" : "Latest activity"}</h2>
      {#if feed.error || (myTimeline && people.error)}
        <div class="empty" role="alert"><CloudOff /><h3>Feed unavailable</h3>
          <p>{errorText(feed.error || people.error)}</p><Button variant="outline" onclick={feed.error ? feed.refresh : people.refresh}>Try again</Button></div>
      {/if}
      {#if (feed.loading || (myTimeline && people.loading)) && !visibleItems.length}
        <div aria-busy="true" aria-label="Loading tweets">
          {#each [1, 2, 3] as index (index)}
            <div class="skeleton-row"><Skeleton class="h-3 w-1/4" /><Skeleton class="h-3 w-4/5" /></div>
          {/each}
        </div>
      {:else if !visibleItems.length && !feed.error && !(myTimeline && people.error)}
        <div class="empty"><Feather /><h3>{myTimeline ? "No activity yet" : "No tweets yet"}</h3><p>{myTimeline ? "Your tweets and retweets will appear here." : "Start the conversation with the first tweet."}</p>
          <Button variant="outline" onclick={() => document.getElementById("tweet-body")?.focus()}>Write a tweet</Button></div>
      {:else}
        {#each visibleItems as item (activityKey(item))}
          {@const key = activityKey(item)}
          <ActivityRow {item} bind:editor saveEdit={(body) => editTweet(item.tweet_id, body)} own={item.author_id === me?.user_id} busy={pendingTweets.has(item.tweet_id)}
            expanded={thread === key} setExpanded={(open) => { thread = open ? key : null; }}
            change={(action) => changeTweet(item, action)} refreshFeed={feed.refresh} />
        {/each}
      {/if}
    </main>
    <aside class="people" aria-label="People">
      <div class="side-title"><h2>People</h2><Users size={19} /></div>
      {#if people.error}
        <p role="alert" class="error-text">{errorText(people.error)}</p><Button variant="outline" onclick={people.refresh}>Retry people</Button>
      {/if}
      {#if people.loading && !people.items.length}
        <Skeleton class="my-4 h-6 w-4/5" />
      {:else}
        {#each people.items as user (user.user_id)}
          <div class="person">
            <div class="user-info"><UserAvatar id={user.user_id} name={user.name} small /><strong>{user.name}</strong></div>
            {#if user.user_id === me?.user_id}<span class="secondary">You</span>
            {:else}
              <Button size="sm" variant={user.is_following ? "default" : "outline"} disabled={pendingUsers.has(user.user_id)}
                aria-label={(user.is_following ? "Unfollow " : "Follow ") + user.name} onclick={() => follow(user)}>
                {user.is_following ? "Unfollow" : "Follow"}
              </Button>
            {/if}
          </div>
        {/each}
      {/if}
      {#if followError}<p role="alert" class="error-text">{followError}</p>{/if}
    </aside>
  </div>
</div>
