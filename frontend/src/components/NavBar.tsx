interface Props {
  page: string;
  setPage: (page: string) => void;
}

const PAGES = ["Upload", "Jobs", "Settings", "Logs"];

export function NavBar({ page, setPage }: Props) {
  return (
    <nav className="nav">
      {PAGES.map((item) => (
        <button
          key={item}
          className={item === page ? "nav-btn active" : "nav-btn"}
          onClick={() => setPage(item)}
        >
          {item}
        </button>
      ))}
    </nav>
  );
}
