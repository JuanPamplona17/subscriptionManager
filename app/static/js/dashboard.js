const labelsElement = document.getElementById("chart-labels");
const valuesElement = document.getElementById("chart-values");

if (labelsElement && valuesElement) {
  const labels = JSON.parse(labelsElement.textContent);
  const values = JSON.parse(valuesElement.textContent);

  const canvas = document.getElementById("categoryChart");

  if (canvas && labels.length > 0) {
    new Chart(canvas, {
      type: "doughnut",

      data: {
        labels: labels,
        datasets: [
          {
            data: values,
            backgroundColor: [
              "#635bdb",
              "#16a085",
              "#f59e0b",
              "#3b82f6",
              "#ec4899",
              "#64748b",
              "#14b8a6",
            ],
            borderWidth: 0,
            hoverOffset: 6,
          },
        ],
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,

        plugins: {
          legend: {
            position: "bottom",
          },

          tooltip: {
            callbacks: {
              label: function (context) {
                const value = new Intl.NumberFormat("es-CO", {
                  style: "currency",
                  currency: "COP",
                  maximumFractionDigits: 0,
                }).format(context.raw);

                return `${context.label}: ${value}`;
              },
            },
          },
        },
      },
    });
  }
}
