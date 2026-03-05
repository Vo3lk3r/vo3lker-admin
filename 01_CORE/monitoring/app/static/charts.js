window.Vo3lkrCharts = {
  drawHistory(canvasId, values) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;

    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#011008";
    ctx.fillRect(0, 0, width, height);

    ctx.strokeStyle = "#145c39";
    for (let y = 0; y <= 100; y += 25) {
      const py = height - (y / 100) * height;
      ctx.beginPath();
      ctx.moveTo(0, py);
      ctx.lineTo(width, py);
      ctx.stroke();
    }

    if (!values || values.length < 2) return;

    ctx.strokeStyle = "#39ff87";
    ctx.lineWidth = 2;
    ctx.beginPath();
    values.forEach((v, i) => {
      const x = (i / (values.length - 1)) * width;
      const nv = Math.max(0, Math.min(100, Number(v) || 0));
      const y = height - (nv / 100) * height;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  },
};
