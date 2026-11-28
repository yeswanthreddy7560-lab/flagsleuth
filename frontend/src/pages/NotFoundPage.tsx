import { Compass, Home } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, PageHeader } from "../components/ui";

export function NotFoundPage() {
  return (
    <div>
      <PageHeader
        kicker="404 / off the record"
        title="This page is not in the case file."
        description="The address does not match any workspace, investigation, findings, or approval view."
      />
      <EmptyState
        title="Nothing filed here."
        description="Return to the evidence room or open a new investigation."
        icon={<Compass className="h-5 w-5" />}
        action={
          <Link to="/" className="btn-primary">
            <Home className="h-4 w-4" />
            Back to workspace
          </Link>
        }
      />
    </div>
  );
}
