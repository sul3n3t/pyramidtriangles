<script>
  import { onMount } from 'svelte';
  import Icon from 'svelte-awesome';
  import chevronRight from 'svelte-awesome/icons/chevronRight';
  import cog from 'svelte-awesome/icons/cog';
  import trash from 'svelte-awesome/icons/trash';

  import IconButton from './IconButton.svelte';
  import KnobList from './KnobList.svelte';
  import { request } from './api.js';
  import { playlist } from './state.svelte.js';

  let { entryId, show } = $props();

  let dialog;
  let knobs = $state.raw([]);

  // Loads the knobs that the show has, and the settings saved for this entry.
  onMount(async () => {
    const showKnobs = await request('GET', `show_knob/${show}`);
    const settings = await request('GET', `playlist/entries/${entryId}`);
    knobs = showKnobs.map((knob) => ({ ...knob, value: { ...knob.value, setting: settings[knob.name] } }));
  });

  const saveSetting = (name, value) => request('POST', `playlist/entries/${entryId}`, { [name]: value });

  // The dialog's contents fill it, so an event on the dialog itself is on the backdrop around it.
  const onBackdrop = (event) => event.target === dialog;
  // Dragging from inside the dialog to the backdrop also counts as a click there, but shouldn't close it.
  let pressedBackdrop = false;
  const closeOnBackdrop = (event) => {
    if (pressedBackdrop && onBackdrop(event)) dialog.close();
  };
</script>

<li class="flex items-center justify-between p-1">
  <button
    class="flex grow cursor-pointer items-center rounded-md py-2 text-left active:bg-gray-700"
    onclick={() => playlist.play(entryId)}
  >
    <span class="w-4">
      {#if playlist.playing === entryId}
        <Icon data={chevronRight} label="Playing" />
      {/if}
    </span>
    {show}
  </button>
  {#if knobs.length}
    <IconButton icon={cog} label="{show} settings" onclick={() => dialog.showModal()} />
  {/if}
  <IconButton icon={trash} label="Remove {show}" onclick={() => playlist.remove(entryId)} />

  <!-- Escape closes it too, so the keyboard doesn't need the click handler. -->
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
  <dialog
    bind:this={dialog}
    class="m-auto w-80 max-w-full rounded-md bg-gray-800 text-white backdrop:bg-black/60"
    aria-label="{show} Settings"
    onpointerdown={(event) => (pressedBackdrop = onBackdrop(event))}
    onclick={closeOnBackdrop}
  >
    <div class="p-6">
      <h2 class="mb-4 text-xl">{show} Settings</h2>
      <KnobList {knobs} onchange={saveSetting} />
    </div>
  </dialog>
</li>
