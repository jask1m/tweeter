<script lang="ts">
  import * as Avatar from "$lib/components/ui/avatar";
  let { id, name, small = false }: { id: number; name: string; small?: boolean } = $props();
  const initials = $derived(name.split(/\s+/).filter(Boolean).map(word => [...word][0]).slice(0, 2).join(""));
</script>

<Avatar.Root aria-hidden="true" class={small ? "size-8" : "size-10"}>
  <Avatar.Fallback class={'initials tone-' + (id % 3)}>{initials}</Avatar.Fallback>
</Avatar.Root>
