<script>
  import MiniChart from './MiniChart.svelte';
  
  export let game;
  
  // Calculate trend (this would use historical data in production)
  function getTrend() {
    // For now, just return random trend
    const trends = ['↑', '↓', '→'];
    return trends[Math.floor(Math.random() * trends.length)];
  }
  
  // Export game data to CSV
  async function exportCSV(game) {
    try {
      // Fetch 30-day history
      const res = await fetch(`http://localhost:8000/api/games/${game.app_id || game.id}/history?days=30`);
      const data = await res.json();
      
      if (data.data && data.data.length > 0) {
        // Create CSV content
        let csv = 'Date,Players,Positive Reviews\n';
        data.data.forEach(row => {
          const date = new Date(row.date).toLocaleDateString();
          csv += `${date},${row.players},${row.positive_reviews || 0}\n`;
        });
        
        // Download file
        const blob = new Blob([csv], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${game.name.replace(/[^a-z0-9]/gi, '_')}_analytics.csv`;
        a.click();
        window.URL.revokeObjectURL(url);
      }
    } catch (e) {
      console.error('Export failed:', e);
      alert('Failed to export data');
    }
  }
  
  const trend = getTrend();
  const trendColor = trend === '↑' ? 'text-green-500' : trend === '↓' ? 'text-red-500' : 'text-gray-500';
</script>

<div class="bg-gray-900 rounded-lg p-6 border border-gray-800 hover:border-pink-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-pink-500/10">
  <div class="flex justify-between items-start mb-4">
    <h3 class="text-xl font-bold truncate flex-1">{game.name}</h3>
    <span class="{trendColor} text-2xl font-bold">{trend}</span>
  </div>
  
  <div class="space-y-3">
    <div>
      <p class="text-gray-400 text-sm">Current Players</p>
      <p class="text-2xl font-mono text-pink-500">
        {(game.current_players || 0).toLocaleString()}
      </p>
    </div>
    
    <!-- Mini Chart -->
    <div class="mt-3 mb-3">
      <MiniChart gameId={game.app_id || game.id} />
    </div>
    
    {#if game.price}
      <div>
        <p class="text-gray-400 text-sm">Price</p>
        <p class="text-lg">{game.price}</p>
      </div>
    {/if}
    
    {#if game.positive_reviews !== undefined}
      <div>
        <p class="text-gray-400 text-sm">Reviews</p>
        <div class="flex items-center gap-2 text-sm">
          <span class="text-green-500">👍 {game.positive_reviews || 0}</span>
          {#if game.negative_reviews !== undefined}
            <span class="text-red-500">👎 {game.negative_reviews || 0}</span>
          {/if}
        </div>
      </div>
    {/if}
    
    <div class="flex gap-2 mt-4">
      <button class="flex-1 bg-gray-800 hover:bg-gray-700 py-2 rounded text-sm transition-colors">
        View Details →
      </button>
      <button 
        on:click={() => exportCSV(game)}
        class="bg-pink-600 hover:bg-pink-700 px-4 py-2 rounded text-sm transition-colors"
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