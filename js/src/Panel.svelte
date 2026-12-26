<script>
  // One of the gray boxes. `actions` are the buttons next to its title.
  let { title, actions, children } = $props();
</script>

<section class="rounded-md bg-gray-800 p-2">
  <div class="flex items-center justify-between">
    <h2 class="my-2 text-lg">{title}</h2>
    {@render actions?.()}
  </div>
  {@render children()}
</section>
