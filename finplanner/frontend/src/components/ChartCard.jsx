import Card from "./Card";
import ChartBar from "./ChartBar";
import { legendNames } from "../data/mockData";

export default function ChartCard({ data }) {
  return (
    <Card>
      <div className="chart-header">
        <h2>Inflow & Income</h2>
        <div className="legend">
          <span><i className="dot income-dot" /> {legendNames[0]}</span>
          <span><i className="dot expenses-dot" /> {legendNames[1]}</span>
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