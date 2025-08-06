<script>
  export let game;
  
  async function exportCSV(game) {
    // For Itch games, we'll export different data
    try {
      const data = {
        name: game.name,
        views: game.views || 0,
        downloads: game.downloads || 0,
        rating: game.rating_score || 0,
        price: game.price || 'Free',
        last_updated: game.last_updated
      };
      
      // Create CSV content
      let csv = 'Metric,Value\n';
      csv += `Game Name,${data.name}\n`;
      csv += `Total Views,${data.views}\n`;
      csv += `Total Downloads,${data.downloads}\n`;
      csv += `Rating,${data.rating}/5\n`;
      csv += `Price,${data.price}\n`;
      csv += `Last Updated,${new Date(data.last_updated).toLocaleDateString()}\n`;
      
      // Download file
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${game.name.replace(/[^a-z0-9]/gi, '_')}_itch_stats.csv`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      console.error('Export failed:', e);
      alert('Failed to export data');
    }
  }
</script>

<div class="bg-gray-900 rounded-lg p-6 border border-gray-800 hover:border-green-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-green-500/10">
  <div class="flex justify-between items-start mb-4">
    <div class="flex-1">
      <h3 class="text-xl font-bold truncate">{game.name}</h3>
      <p class="text-xs text-green-400 mt-1">🎯 Itch.io</p>
    </div>
  </div>
  
  <div class="space-y-3">
    {#if game.views !== undefined}
      <div>
        <p class="text-gray-400 text-sm">Views</p>
        <p class="text-2xl font-mono text-green-400">
          {(game.views || 0).toLocaleString()}
        </p>
      </div>
    {/if}
    
    {#if game.downloads !== undefined}
      <div>
        <p class="text-gray-400 text-sm">Downloads</p>
        <p class="text-xl font-mono text-green-400">
          {(game.downloads || 0).toLocaleString()}
        </p>
      </div>
    {/if}
    
    {#if game.rating_score}
      <div>
        <p class="text-gray-400 text-sm">Rating</p>
        <div class="flex items-center gap-2">
          <span class="text-yellow-400">{'⭐'.repeat(Math.round(game.rating_score))}</span>
          <span class="text-sm text-gray-400">({game.rating_count || 0} reviews)</span>
        </div>
      </div>
    {/if}
    
    {#if game.price}
      <div>
        <p class="text-gray-400 text-sm">Price</p>
        <p class="text-lg">{game.price}</p>
      </div>
    {/if}
    
    <div class="flex gap-2 mt-4">
      <a 
        href="https://{game.slug?.replace('/', '.itch.io/')}"
        target="_blank"
        rel="noopener noreferrer"
        class="flex-1 bg-gray-800 hover:bg-gray-700 py-2 rounded text-sm transition-colors text-center"
      >
        View on Itch →
      </a>
      <button 
        on:click={() => exportCSV(game)}
        class="bg-green-600 hover:bg-green-700 px-4 py-2 rounded text-sm transition-colors"
        title="Export CSV"
      >
        📊
      </button>
    </div>
  </div>
  
  {#if game.last_updated}
    <p class="text-xs text-gray-500 mt-4">
      Updated: {new Date(game.last_updated).toLocaleString()}
    </p>
  {/if}
</div>