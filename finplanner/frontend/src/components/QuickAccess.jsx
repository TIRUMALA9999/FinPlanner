import Card from "./Card";
import QuickAccessItem from "./QuickAccessItem";
import { FiCreditCard, FiFolder, FiTrendingUp, FiPieChart } from "react-icons/fi";

const icons = {
  Account: <FiCreditCard />,
  Projects: <FiFolder />,
  Forecast: <FiTrendingUp />,
  "Money & Cashflow": <FiPieChart />,
};

export default function QuickAccess({ items }) {
  return (
    <Card title="Quick access">
      {items.map((item) => (
        <QuickAccessItem key={item} label={item} icon={icons[item]} />
      ))}
    </Card>
  );
}