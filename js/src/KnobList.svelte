<script>
  import HSVKnob from './HSVKnob.svelte';
  import ValueKnob from './ValueKnob.svelte';

  // `knobs` has the form that Knobs.json_array in Python creates. A `setting` replaces the knob's default. `onchange` is called with a knob's name and new value.
  let { knobs, onchange } = $props();

  const components = { HSVKnob, ValueKnob };
</script>

<ul>
  {#each knobs as knob (knob.name)}
    {const Knob = $derived(components[knob.type])}
    <li>
      <Knob
        name={knob.name}
        value={knob.value}
        setting={knob.setting}
        onchange={(value) => onchange(knob.name, value)}
      />
    </li>
  {/each}
</ul>
