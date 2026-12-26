<script>
  import { onMount } from 'svelte';
  import playCircle from 'svelte-awesome/icons/playCircle';
  import plusCircle from 'svelte-awesome/icons/plusCircle';

  import IconButton from './IconButton.svelte';
  import Panel from './Panel.svelte';
  import { request } from './api.js';
  import { playlist } from './state.svelte.js';

  let shows = $state.raw([]);

  onMount(async () => {
    shows = (await request('GET', 'shows')).shows;
  });
</script>

<Panel title="Show Selector">
  <ul class="divide-y divide-gray-700">
    {#each shows as { name, description } (name)}
      <li class="flex items-center justify-between p-1">
        <div>
          <div>{name}</div>
          <div class="text-sm text-gray-300">{description}</div>
        </div>
        <div class="flex">
          <IconButton icon={playCircle} label="Play {name}" onclick={() => request('POST', 'shows', { data: name })} />
          <IconButton icon={plusCircle} label="Add {name} to playlist" onclick={() => playlist.add(name)} />
        </div>
      </li>
    {/each}
  </ul>
</Panel>
