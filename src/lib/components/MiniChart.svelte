<script>
  import { onMount, onDestroy } from 'svelte';
  import Chart from 'chart.js/auto';
  
  export let gameId;
  export let height = 60;
  
  let canvas;
  let chart;
  let loading = true;
  
  async function loadChartData() {
    try {
      const response = await fetch(`http://localhost:8000/api/games/${gameId}/history?days=7`);
      const data = await response.json();
      
      if (data.data && data.data.length > 0) {
        createChart(data.data);
      }
    } catch (error) {
      console.error('Failed to load chart data:', error);
    } finally {
      loading = false;
    }
  }
  
  function createChart(historyData) {
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Prepare data
    const labels = historyData.map(d => {
      const date = new Date(d.date);
      return date.toLocaleDateString('en', { month: 'short', day: 'numeric' });
    });
    
    const playerCounts = historyData.map(d => d.players);
    
    // Create gradient
    const gradient = ctx.createLinearGradient(0, 0, 0, height);
    gradient.addColorStop(0, 'rgba(236, 72, 153, 0.3)');
    gradient.addColorStop(1, 'rgba(236, 72, 153, 0.0)');
    
    chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [{
          data: playerCounts,
          borderColor: '#ec4899',
          backgroundColor: gradient,
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.4,
          fill: true
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: { enabled: false }
        },
        scales: {
          x: { display: false },
          y: { display: false }
        },
        elements: {
          line: {
            borderJoinStyle: 'round'
          }
        }
      }
    });
  }
  
  onMount(() => {
    loadChartData();
  });
  
  onDestroy(() => {
    if (chart) {
      chart.destroy();
    }
  });
</script>

<div class="relative" style="height: {height}px">
  {#if loading}
    <div class="flex items-center justify-center h-full">
      <div class="text-gray-600 text-xs">Loading chart...</div>
    </div>
  {:else}
    <canvas bind:this={canvas}></canvas>
  {/if}
</div>