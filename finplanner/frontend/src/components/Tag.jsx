export default function Tag({ children }) {
  const isSupplier = children === "Supplier";
  return <span className={isSupplier ? "tag tag-dark" : "tag"}>{children}</span>;
}