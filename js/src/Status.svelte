<script>
  import { status } from './state.svelte.js';
</script>

{#if status.show}
  <span>running <strong>{status.show}</strong> : {status.secondsRemaining} seconds remaining</span>
{:else}
  <em>...loading</em>
{/if}
