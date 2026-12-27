<script>
  import { onMount } from 'svelte';

  import Slider from './Slider.svelte';
  import { request } from './api.js';

  // `path` is the endpoint that has the value. The slider shows `scale` times that value.
  let { label, path, min, max, step = 1, initial, scale = 1 } = $props();

  // svelte-ignore state_referenced_locally
  let value = $state(initial);

  onMount(async () => {
    const data = await request('GET', path);
    value = data.value * scale;
  });
</script>

<Slider {label} {min} {max} {step} bind:value onchange={() => request('POST', path, { value: value / scale })} />
