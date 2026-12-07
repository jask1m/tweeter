export interface User {
  user_id: number;
  name: string;
  is_following: boolean;
}

export interface Activity {
  activity_type: "tweet" | "retweet";
  tweet_id: number;
  author_id: number;
  author: string;
  body: string;
  activity_at: string;
  retweeted_by_id: number | null;
  retweeted_by: string | null;
  like_count: number;
  comment_count: number;
  retweet_count: number;
  has_liked: boolean;
  has_retweeted: boolean;
}

export interface Comment {
  comment_id: number;
  author: string;
  body: string;
  created_at: string;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request(path: string, options: RequestInit) {
  const response = await fetch("/api" + path, options);
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const message = typeof data?.detail === "string" ? data.detail : "The request failed. Please try again.";
    throw new ApiError(response.status, message);
  }
  return response;
}

export async function read<T>(path: string, signal?: AbortSignal): Promise<T> {
  return (await request(path, { signal })).json();
}

export async function write(path: string, method: "POST" | "PUT" | "DELETE", body?: string) {
  const options: RequestInit = { method };
  if (body !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify({ body });
  }
  await request(path, options);
}

export function errorText(error: unknown) {
  return error instanceof ApiError ? error.message : "Couldn’t reach Tweeter. Please try again.";
}

export function activityKey(item: Activity) {
  return [item.activity_type, item.tweet_id, item.retweeted_by_id].join(":");
}

const timeOptions = { hour: "numeric", minute: "2-digit" } as const;
const timeFormat = new Intl.DateTimeFormat(undefined, timeOptions);
const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  ...timeOptions, month: "short", day: "numeric",
});

export function displayTime(iso: string) {
  const date = new Date(iso);
  const today = date.toDateString() === new Date().toDateString();
  return (today ? timeFormat : dateTimeFormat).format(date);
}
