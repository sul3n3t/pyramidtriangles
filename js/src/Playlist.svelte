<script>
  import Panel from './Panel.svelte';
  import PlaylistItem from './PlaylistItem.svelte';
  import { playlist } from './state.svelte.js';
</script>

<Panel title="Playlist">
  {#snippet actions()}
    <button class="cursor-pointer rounded-md bg-black p-1" onclick={() => playlist.clear()}>Reset</button>
  {/snippet}

  <ul class="divide-y divide-gray-700">
    {#each playlist.entries as [entryId, show] (entryId)}
      <PlaylistItem {entryId} {show} />
    {/each}
  </ul>
</Panel>
