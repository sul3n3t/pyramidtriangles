<script>
  import { onMount } from 'svelte';

  import GlobalSettings from './GlobalSettings.svelte';
  import PlayingSettings from './PlayingSettings.svelte';
  import Playlist from './Playlist.svelte';
  import ShowSelector from './ShowSelector.svelte';
  import Status from './Status.svelte';
  import { startPolling } from './state.svelte.js';

  onMount(startPolling);
</script>

<nav class="fixed top-0 z-10 w-full bg-pink-700 p-3 text-lg">
  Triangle Shows | <Status />
</nav>

<main class="m-4 mt-20 grid grid-cols-1 gap-4 md:grid-cols-2">
  <div>
    <ShowSelector />
  </div>
  <div class="flex flex-col gap-1">
    <GlobalSettings />
    <Playlist />
    <PlayingSettings />
  </div>
</main>
