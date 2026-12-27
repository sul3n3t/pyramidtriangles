<script>
  // `onchange` is called when the slider is released, not while it moves.
  let { label, min, max, step = 1, value = $bindable(), onchange } = $props();
</script>

<label class="m-1 flex flex-col">
  <span class="flex justify-between">
    {label}
    <output>{value}</output>
  </span>
  <input
    class="my-3 cursor-pointer accent-white"
    type="range"
    aria-label={label}
    {min}
    {max}
    {step}
    bind:value
    {onchange}
  />
</label>
