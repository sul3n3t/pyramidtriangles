<script>
  import { untrack } from 'svelte';

  import Slider from './Slider.svelte';

  let { name, value, setting, onchange } = $props();

  // A knob that goes from 0 to 1 is shown as a percentage.
  const scale = $derived(value.min === 0 && value.max === 1 ? 100 : 1);
  // Rounding hides floating point errors, such as 0.55 * 100 = 55.00000000000001.
  const toShown = (number) => Number((number * scale).toFixed(6));

  // Only the first value matters. After that, the person moves the slider.
  let shown = $state(untrack(() => toShown(setting ?? value.default)));
</script>

<Slider
  label={name}
  min={toShown(value.min)}
  max={toShown(value.max)}
  step={toShown(value.step)}
  bind:value={shown}
  onchange={() => onchange(shown / scale)}
/>
