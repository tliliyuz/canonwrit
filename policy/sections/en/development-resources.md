## Resources and browser acceptance

- Use a single space for page acceptance: do not open a new space for a single task, and do not occupy, take over, or close a space or tab the owner is using; navigate within the same tab for step-by-step acceptance.
- Before acceptance, inspect the browser tabs, processes, containers, and VMs currently used by this repository, and start only the browser, services, containers, and VMs this task needs.
- When acceptance ends, close all tabs and spaces opened this time, stop the processes and containers started this time (`docker compose down` or equivalent), shut down the VMs started this time, and clean up the port mappings, volumes, and networks created this time; do not leave services or containers running.
- Confirm ownership before starting containers and VMs; when you cannot tell whether they were started this time, ask the owner first—do not keep them by default and do not delete instances others are running; do not stop the owner's long-running Docker daemon or host services.
- Get the owner's confirmation before opening concurrent processes, containers, or VMs, or running parallel acceptance; when ownership cannot be confirmed, ask the owner first.
