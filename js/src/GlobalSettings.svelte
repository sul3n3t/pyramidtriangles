<script>
  import GlobalSetting from './GlobalSetting.svelte';
  import Panel from './Panel.svelte';
</script>

<Panel title="Global Settings">
  <GlobalSetting label="Brightness" path="brightness" min={0} max={100} initial={100} />
  <GlobalSetting label="Show duration (s)" path="cycle_time" min={10} max={120} step={10} initial={60} />
  <!-- The server uses a multiplier, where 1 is 100% -->
  <GlobalSetting label="Speed Percentage" path="speed" min={50} max={200} step={25} initial={100} scale={100} />
</Panel>
