<script>
  import Icon from 'svelte-awesome';

  let { icon, label, onclick } = $props();
</script>

<button class="m-1 cursor-pointer" aria-label={label} title={label} {onclick}>
  <Icon data={icon} scale="2" />
</button>
