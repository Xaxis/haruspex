import Link from "next/link";

export default function NotFound() {
  return (
    <div className="column">
      <h1>Not in the record</h1>
      <p>
        No page here. The <Link href="/">front page</Link> lists everything the site has.
      </p>
    </div>
  );
}
