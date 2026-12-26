<script>
  import KnobList from './KnobList.svelte';
  import Panel from './Panel.svelte';
  import { request } from './api.js';
  import { status } from './state.svelte.js';
</script>

{#if status.knobs.length}
  <Panel title="Now Playing - {status.show}">
    <em class="text-sm">Note: affects running show and choices are not saved</em>
    <!-- Knobs only read their value once, so make new ones each time that a show starts. -->
    {#key status.started}
      <KnobList
        knobs={status.knobs}
        onchange={(name, value) => request('POST', 'show_knob', { show: status.show, name, value })}
      />
    {/key}
  </Panel>
{/if}
