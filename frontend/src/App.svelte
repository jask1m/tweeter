<script>
  import { onMount } from 'svelte';

  const demoUserId = 1;
  const limit = 500;
  const navigation = ['Home', 'People', 'Profile'];
  const dateFormat = new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  });

  let page = $state('Home');
  let tab = $state('All posts');
  let users = $state([]);
  let feed = $state([]);
  let busy = $state(false);
  let ready = $state(false);
  let error = $state('');
  let draft = $state('');
  let openThread = $state('');
  let comments = $state([]);
  let reply = $state('');
  let threadLoading = $state(false);
  let threadError = $state('');
  let threadRequest = 0;

  let me = $derived(users.find((user) => user.user_id === demoUserId));
  let others = $derived(users.filter((user) => user.user_id !== demoUserId));
  let following = $derived(new Set(others.filter((user) => user.is_following).map((user) => user.user_id)));
  let timeline = $derived(feed.filter((post) => {
    const publisher = post.retweeted_by_id ?? post.author_id;
    if (page === 'Profile') return publisher === demoUserId;
    return tab === 'All posts' || following.has(publisher);
  }));

  function lengthOf(text) {
    return Array.from(text).length;
  }

  function canSend(text) {
    return Boolean(text.trim()) && lengthOf(text) <= limit;
  }

  function initials(name) {
    const parts = name.trim().split(/\s+/);
    return (parts[0][0] + (parts.length > 1 ? parts.at(-1)[0] : '')).toUpperCase();
  }

  function activityKey(post) {
    return post.tweet_id + '-' + (post.retweeted_by_id ?? 'original');
  }

  async function api(path, method = 'GET', body) {
    const options = { method };
    if (body !== undefined) {
      options.headers = { 'Content-Type': 'application/json' };
      options.body = JSON.stringify({ body });
    }
    const response = await fetch('/api' + path, options);
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      const message = typeof data.detail === 'string' ? data.detail : 'Request failed (' + response.status + ').';
      throw new Error(message);
    }
    if (response.status !== 204) return response.json();
  }

  async function refreshData() {
    const [newFeed, newUsers] = await Promise.all([api('/feed'), api('/users')]);
    feed = newFeed;
    users = newUsers;
    ready = true;
  }

  async function refresh() {
    if (busy) return;
    busy = true;
    error = '';
    try {
      await refreshData();
    } catch {
      error = 'Could not load Tweeter. Check that the API and database are running, then refresh.';
    } finally {
      busy = false;
    }
  }

  async function change(path, method, body, afterSave) {
    if (busy) return;
    busy = true;
    error = '';
    try {
      await api(path, method, body);
      if (afterSave) await afterSave();
      try {
        await refreshData();
      } catch {
        error = 'Your change was saved. Refresh to load the latest activity.';
      }
    } catch (cause) {
      error = cause.message || 'Could not complete the request. Please try again.';
    } finally {
      busy = false;
    }
  }

  function follow(user) {
    return change('/users/' + user.user_id + '/follow', user.is_following ? 'DELETE' : 'PUT');
  }

  function react(post, action, active) {
    return change('/tweets/' + post.tweet_id + '/' + action, active ? 'DELETE' : 'PUT');
  }

  function publish() {
    if (!canSend(draft) || !me) return;
    return change('/tweets', 'POST', draft, () => {
      draft = '';
      tab = 'All posts';
    });
  }

  function removePost(post) {
    if (window.confirm('Delete this post and its replies?')) {
      return change('/tweets/' + post.tweet_id, 'DELETE');
    }
  }

  function closeThread() {
    threadRequest++;
    openThread = '';
    comments = [];
    reply = '';
    threadError = '';
    threadLoading = false;
  }

  async function loadThread(post) {
    const request = ++threadRequest;
    threadLoading = true;
    threadError = '';
    try {
      const rows = await api('/tweets/' + post.tweet_id + '/comments');
      if (request === threadRequest) comments = rows;
    } catch {
      if (request === threadRequest) threadError = 'Could not load replies.';
    } finally {
      if (request === threadRequest) threadLoading = false;
    }
  }

  function toggleThread(post) {
    const key = activityKey(post);
    const closing = key === openThread;
    closeThread();
    if (!closing) {
      openThread = key;
      loadThread(post);
    }
  }

  function sendReply(post) {
    if (!canSend(reply) || !me) return;
    return change('/tweets/' + post.tweet_id + '/comments', 'POST', reply, async () => {
      if (openThread === activityKey(post)) {
        reply = '';
        await loadThread(post);
      }
    });
  }

  function navigate(destination) {
    page = destination;
    closeThread();
    window.scrollTo(0, 0);
  }

  onMount(refresh);
</script>

{#snippet avatar(name)}
  <span class="avatar" aria-hidden="true">{initials(name)}</span>
{/snippet}

<div class="shell">
  <aside class="rail">
    <p class="brand">Tweeter</p>
    <nav aria-label="Main navigation">
      {#each navigation as item}
        <button class:current={page === item} aria-current={page === item ? 'page' : undefined} onclick={() => navigate(item)}>
          {item}
        </button>
      {/each}
    </nav>
  </aside>

  <main>
    <header class="page-heading">
      <h1>{page}</h1>
      <button class="refresh-button" aria-label="Refresh data" disabled={busy} onclick={refresh}>Refresh</button>
    </header>

    {#if error}
      <div class="error" role="alert">{error}</div>
    {/if}

    {#if page === 'Home'}
      <div class="tabs" aria-label="Feed filter" role="group">
        {#each ['All posts', 'Following'] as option}
          <button class:selected={tab === option} aria-pressed={tab === option} onclick={() => { tab = option; closeThread(); }}>{option}</button>
        {/each}
      </div>
      <form class="compose" onsubmit={(event) => { event.preventDefault(); publish(); }}>
        {#if me}<small>Posting as {me.name}</small>{/if}
        <textarea aria-label="Post text" placeholder="What’s happening?" rows="2" bind:value={draft} disabled={busy || !me}></textarea>
        <div class="compose-actions">
          <small class:over={lengthOf(draft) > limit}>{lengthOf(draft)} / {limit}</small>
          <button class="primary" disabled={busy || !me || !canSend(draft)}>Post</button>
        </div>
      </form>
    {:else if page === 'Profile' && me}
      <section class="profile-intro">
        <h2>{me.name}</h2>
        <small>Demo account</small>
        <p><strong>{timeline.length}</strong> {timeline.length === 1 ? 'post' : 'posts'} <span>·</span> <strong>{following.size}</strong> following</p>
      </section>
    {/if}

    {#if !ready}
      {#if !error}<p class="empty" role="status">Loading Tweeter…</p>{/if}
    {:else if page === 'People'}
      {#each others as user (user.user_id)}
        <div class="person">
          {@render avatar(user.name)}
          <strong>{user.name}</strong>
          <button class="follow" class:following={user.is_following} aria-label={(user.is_following ? 'Unfollow ' : 'Follow ') + user.name} aria-pressed={user.is_following} disabled={busy} onclick={() => follow(user)}>
            {user.is_following ? 'Following' : 'Follow'}
          </button>
        </div>
      {:else}
        <p class="empty">No other accounts yet.</p>
      {/each}
    {:else}
      {#each timeline as post (activityKey(post))}
        <article class="post">
          {#if post.activity_type === 'retweet'}
            <div class="reposted">{post.retweeted_by} retweeted</div>
          {/if}
          <div class="post-row">
            {@render avatar(post.author)}
            <div class="post-content">
              <div class="byline">
                <strong>{post.author}</strong>
                <span aria-hidden="true">·</span>
                <time datetime={post.activity_at}>{dateFormat.format(new Date(post.activity_at))}</time>
              </div>
              <p class="body">{post.body}</p>
              <div class="post-actions">
                <button aria-label={'Replies, ' + post.comment_count} aria-expanded={openThread === activityKey(post)} onclick={() => toggleThread(post)}>
                  Replies ({post.comment_count})
                </button>
                <button class:retweeted={post.has_retweeted} aria-label={post.has_retweeted ? 'Undo retweet' : 'Retweet'} aria-pressed={post.has_retweeted} disabled={busy || !me} onclick={() => react(post, 'retweet', post.has_retweeted)}>
                  {post.has_retweeted ? 'Undo retweet' : 'Retweet'} ({post.retweet_count})
                </button>
                <button class:liked={post.has_liked} aria-label={post.has_liked ? 'Unlike' : 'Like'} aria-pressed={post.has_liked} disabled={busy || !me} onclick={() => react(post, 'like', post.has_liked)}>
                  {post.has_liked ? 'Unlike' : 'Like'} ({post.like_count})
                </button>
                {#if post.author_id === demoUserId}
                  <button class="delete" aria-label="Delete post" disabled={busy} onclick={() => removePost(post)}>Delete</button>
                {/if}
              </div>
              {#if openThread === activityKey(post)}
                <section class="thread" aria-label="Replies">
                  {#if threadLoading}
                    <small role="status">Loading replies…</small>
                  {:else if threadError}
                    <small role="alert">{threadError} <button class="link" onclick={() => loadThread(post)}>Retry</button></small>
                  {:else}
                    {#each comments as comment (comment.comment_id)}
                      <div>
                        <strong>{comment.author}</strong>
                        <p class="body">{comment.body}</p>
                      </div>
                    {:else}
                      <small>No replies yet.</small>
                    {/each}
                  {/if}
                  <form class="reply-form" onsubmit={(event) => { event.preventDefault(); sendReply(post); }}>
                    <textarea aria-label="Reply text" placeholder="Write a reply…" rows="2" bind:value={reply} disabled={busy || !me}></textarea>
                    <div class="compose-actions">
                      <small class:over={lengthOf(reply) > limit}>{lengthOf(reply)} / {limit}</small>
                      <button class="primary" disabled={busy || !me || !canSend(reply)}>Reply</button>
                    </div>
                  </form>
                </section>
              {/if}
            </div>
          </div>
        </article>
      {:else}
        {#if page === 'Home' && tab === 'Following' && !following.size}
          <p class="empty">Follow someone on the People page to see their posts here.</p>
        {:else}
          <p class="empty">No posts yet.</p>
        {/if}
      {/each}
    {/if}
  </main>
</div>

<style>
  :global(*) {
    box-sizing: border-box;
  }

  :global(body) {
    margin: 0;
    font-family: Arial, sans-serif;
    color: black;
    background: white;
  }

  h1, h2, p {
    margin: 0;
  }

  button, textarea {
    font: inherit;
  }

  button {
    padding: 8px 12px;
    border: 0;
    border-radius: 20px;
    background: transparent;
    cursor: pointer;
  }

  button:hover:enabled {
    background: whitesmoke;
  }

  button:disabled {
    opacity: 0.5;
    cursor: default;
  }

  button:focus-visible, textarea:focus-visible {
    outline: 2px solid royalblue;
  }

  .shell {
    display: grid;
    grid-template-columns: 22% 1fr;
    gap: 20px;
    max-width: 920px;
    margin: auto;
    padding: 0 16px;
  }

  .rail {
    position: sticky;
    top: 0;
    align-self: start;
    padding: 18px 0;
  }

  .brand, .refresh-button, .link {
    color: royalblue;
  }

  .brand {
    margin-bottom: 20px;
    font-size: 26px;
    font-weight: bold;
  }

  nav {
    display: grid;
    gap: 4px;
  }

  nav button {
    text-align: left;
    padding: 12px;
    font-size: 18px;
  }

  nav .current {
    background: aliceblue;
    color: royalblue;
    font-weight: bold;
  }

  .primary, .follow {
    padding: 8px 18px;
    background: royalblue;
    color: white;
    font-weight: bold;
  }

  .primary:hover:enabled, .follow:hover:enabled {
    background: navy;
  }

  main {
    min-width: 0;
    min-height: 100vh;
    border-inline: 1px solid lightgray;
  }

  .page-heading, .compose, .post, .person, .profile-intro, .tabs {
    padding: 18px;
    border-bottom: 1px solid lightgray;
  }

  .page-heading, .person, .compose-actions {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .page-heading {
    justify-content: space-between;
  }

  h1, h2 {
    font-size: 22px;
  }

  .tabs {
    display: flex;
    padding: 0;
  }

  .tabs button {
    flex: 1;
    padding: 14px;
    border-radius: 0;
  }

  .selected {
    font-weight: bold;
    text-decoration: underline royalblue 3px;
    text-underline-offset: 10px;
  }

  .post-row {
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }

  .post-content {
    flex: 1;
    min-width: 0;
  }

  .avatar {
    display: inline-grid;
    place-items: center;
    flex-shrink: 0;
    width: 42px;
    height: 42px;
    border-radius: 50%;
    background: lightblue;
    font-weight: bold;
  }

  textarea {
    width: 100%;
    padding: 8px 0;
    border: 0;
    resize: vertical;
  }

  .compose textarea {
    min-height: 74px;
    font-size: 20px;
  }

  .compose-actions {
    justify-content: flex-end;
    margin-top: 8px;
  }

  small, time, .reposted, .post-actions button {
    color: dimgray;
    font-size: 14px;
  }

  .body {
    margin: 6px 0;
    line-height: 1.5;
    white-space: pre-wrap;
  }

  .body, .byline, .person strong {
    overflow-wrap: anywhere;
  }

  .reposted {
    margin: 0 0 8px 54px;
  }

  .post-actions {
    display: flex;
    flex-wrap: wrap;
  }

  .post-actions button {
    padding: 6px;
  }

  .post-actions .liked, .over, .error { color: firebrick; }
  .post-actions .retweeted { color: green; }
  .delete, .follow { margin-left: auto; }

  .thread, .reply-form {
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid lightgray;
  }

  .empty, .error {
    padding: 18px;
  }

  .error { background: mistyrose; }
  .follow { background: black; }
  .following { background: whitesmoke; color: black; }
  .following:hover:enabled { background: lightgray; }

</style>
