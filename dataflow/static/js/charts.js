function drawSalesCharts({months, groups}) {
  const multipleYears = months[0].year !== months.at(-1).year;
  const labels = months.map(m => multipleYears ? m.label + ' ' + m.year : m.label);
  const compact = new Intl.NumberFormat('es-CL', { notation:'compact', maximumFractionDigits:1 });
  Chart.getChart("trend")?.destroy();
  Chart.getChart("ring")?.destroy();
  const style = getComputedStyle(document.documentElement);
  const color = key => style.getPropertyValue('--' + key).trim();
  const palette = ['chart','aqua','amber','blue','pink'].map(color);
  const colors = groups.map((_, i) => palette[i] || 'hsl(' + (i * 137.5 % 360) + ' 63% 55%)');
  document.querySelectorAll('.legend li').forEach((item, i) =>
    item.style.setProperty('--swatch', colors[i]));
  const tooltip = {
    backgroundColor:color('ink'), titleColor:color('surface'), bodyColor:color('surface'),
    padding:12, cornerRadius:8, displayColors:false
  };
  const base = {
    responsive:true, maintainAspectRatio:false,
    animation:matchMedia('(prefers-reduced-motion: reduce)').matches ? false : {duration:260}
  };
  Chart.defaults.font.family = color('font');
  Chart.defaults.color = color('muted');
  const canvas = document.querySelector('#trend');
  canvas.parentElement.hidden = false;
  const fill = canvas.getContext('2d').createLinearGradient(0, 0, 0, canvas.parentElement.clientHeight);
  fill.addColorStop(0, palette[0] + '42');
  fill.addColorStop(1, palette[0] + '02');
  // Numbers determine geometry only. Labels and tooltips keep preformatted CLP.
  new Chart(canvas, {
    type:months.length === 1 ? 'bar' : 'line',
    data:{labels, datasets:[{
      data:months.map(m => Number(m.value)), borderColor:palette[0], borderWidth:3,
      fill:true, backgroundColor:months.length === 1 ? palette[0] : fill,
      maxBarThickness:76, borderRadius:6, cubicInterpolationMode:'monotone',
      pointBackgroundColor:palette[0], pointBorderColor:color('surface'), pointBorderWidth:2,
      pointRadius:months.length > 24 ? 0 : 4, pointHoverRadius:6
    }]},
    options:{...base, interaction:{mode:'index',intersect:false},
      plugins:{legend:{display:false},tooltip:{...tooltip,callbacks:{
        title:([item]) => months[item.dataIndex].label + ' ' + months[item.dataIndex].year,
        label:item => months[item.dataIndex].amount + ' CLP'
      }}},
      scales:{
        x:{grid:{display:false},border:{display:false},ticks:{maxRotation:0,autoSkipPadding:12}},
        y:{beginAtZero:true,grace:'6%',border:{display:false},grid:{color:color('line')},
          ticks:{maxTicksLimit:6,padding:8,callback:value => '$' + compact.format(value)}}
      }
    }
  });
  document.querySelector('.ring').hidden = false;
  new Chart(document.querySelector('#ring'), {
    type:'doughnut',
    data:{labels:groups.map(g => g.label), datasets:[{
      data:groups.map(g => Number(g.value)), backgroundColor:colors,
      borderColor:color('surface'), borderWidth:groups.length > 1 ? 2 : 0
    }]},
    options:{...base,cutout:'72%',plugins:{legend:{display:false},
      tooltip:{...tooltip,bodyFont:{size:11},callbacks:{
        title:([item]) => item.label.length > 18 ? item.label.slice(0, 16) + '…' : item.label,
        label:({dataIndex:i}) => [groups[i].amount, groups[i].share]
      }, external:({tooltip}) => {
        document.querySelector('.ring div').hidden = tooltip.opacity > 0;
      }}
    }}
  });
}
