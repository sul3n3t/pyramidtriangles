<script>
  import chroma from 'chroma-js';
  import { untrack } from 'svelte';

  let { name, value, setting, onchange } = $props();

  // The color picker uses RGB, and the server uses HSV with a hue from 0 to 1. Only the first value matters.
  let color = $state(
    untrack(() => {
      const { h, s, v } = setting ?? value.default;
      return chroma.hsv(h * 360, s, v).hex('rgb');
    }),
  );

  const change = () => {
    const [h, s, v] = chroma(color).hsv();
    onchange({ h: h / 360, s, v }); // the hue of a gray is NaN, which JSON turns into null
  };
</script>

<label class="m-1 flex flex-col">
  {name}
  <input class="my-2 h-7 w-12 cursor-pointer" type="color" bind:value={color} onchange={change} />
</label>
