import Card from "./Card";
import ChartBar from "./ChartBar";

export default function ChartCard({ data, title, legendNames }) {
  const maxValue = Math.max(...data.flatMap((d) => [d.income, d.expenses]), 1);
  return (
    <Card
      title={title}
      legend={
        <div className="legend">
          <span><i className="dot income-dot" /> {legendNames[0]}</span>
          <span><i className="dot expenses-dot" /> {legendNames[1]}</span>
        </div>
      }
    >
      <div className="chart">
        {data.map((d) => (
          <ChartBar key={d.label} data={d} max={maxValue} />
        ))}
      </div>
    </Card>
  );
}