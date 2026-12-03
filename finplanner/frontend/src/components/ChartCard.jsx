import Card from "./Card";
import ChartBar from "./ChartBar";

export default function ChartCard({ data }) {
  return (
    <Card>
      <div className="chart-header">
        <h2>Inflow & Income</h2>
        <div className="legend">
          <span><i className="dot income-dot" /> Income</span>
          <span><i className="dot expenses-dot" /> Expenses</span>
        </div>
      </div>
      <div className="chart">
        {data.map((d) => (
          <ChartBar key={d.label} data={d} />
        ))}
      </div>
    </Card>
  );
}