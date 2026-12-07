export default function ChartBar({ data }) {
  return (
    <div className="bar-group">
      <div className="bar income-bar" style={{ height: `${data.income}px` }} />
      <div
        className="bar expenses-bar"
        style={{ height: `${data.expenses}px` }}
      />
      <span>{data.label}</span>
    </div>
  );
}
