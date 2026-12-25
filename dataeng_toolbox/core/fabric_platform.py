from dataeng_toolbox.core.base_platform import BasePlatform
from dataeng_toolbox.model import PlatformType


class FabricPlatform(BasePlatform):
    def __init__(self, spark, dbutils) -> None:
        super().__init__(spark, dbutils)
        self.platform_type = PlatformType.FABRIC

    def _get_default_workspace_id(self) -> str:
        """Return the id of the Fabric workspace the current session runs in."""
        runtime = getattr(self.sparkutils, "runtime", None)
        context = getattr(runtime, "context", None) or {}
        workspace_id = context.get("currentWorkspaceId")
        if not workspace_id:
            workspace_id = self.spark.conf.get("trident.workspace.id", None)
        if not workspace_id:
            raise RuntimeError("Unable to determine the default Fabric workspace id.")
        return workspace_id

    def _get_default_lakehouse_id(self, workspace_id: str | None = None) -> str:
        """Return the default lakehouse id for a workspace (defaults to the current workspace).

        For the current workspace the session's attached default lakehouse is used.
        For any other workspace the workspace must contain exactly one lakehouse.
        """
        current_workspace_id = self._get_default_workspace_id()
        workspace_id = workspace_id or current_workspace_id

        if workspace_id == current_workspace_id:
            runtime = getattr(self.sparkutils, "runtime", None)
            context = getattr(runtime, "context", None) or {}
            lakehouse_id = context.get("defaultLakehouseId")
            if lakehouse_id:
                return lakehouse_id

        lakehouses = self.sparkutils.lakehouse.list(workspaceId=workspace_id)
        if not lakehouses:
            raise RuntimeError(f"No lakehouse found in workspace '{workspace_id}'.")
        if len(lakehouses) > 1:
            names = ", ".join(str(lh.get("displayName")) for lh in lakehouses)
            raise RuntimeError(
                f"Workspace '{workspace_id}' has multiple lakehouses ({names}); "
                "cannot determine the default one."
            )
        return lakehouses[0]["id"]

    def _get_lakehouse_id_by_name(self, workspace_id: str, lakehouse_name: str) -> str:
        """Resolve a lakehouse display name (case-insensitive) in a workspace to its id."""
        lakehouses = self.sparkutils.lakehouse.list(workspaceId=workspace_id)
        matches = [
            lh["id"]
            for lh in lakehouses or []
            if str(lh.get("displayName", "")).casefold() == lakehouse_name.casefold()
        ]
        if not matches:
            raise RuntimeError(
                f"Lakehouse '{lakehouse_name}' not found in workspace '{workspace_id}'."
            )
        if len(matches) > 1:
            raise RuntimeError(
                f"Multiple lakehouses named '{lakehouse_name}' found in workspace '{workspace_id}'."
            )
        return matches[0]

    def _get_workspace_id_by_name(self, workspace_name: str) -> str:
        """Resolve a Fabric workspace display name (case-insensitive) to its id."""
        import requests

        token = self.sparkutils.credentials.getToken("pbi")
        headers = {"Authorization": f"Bearer {token}"}
        url = "https://api.fabric.microsoft.com/v1/workspaces"
        params: dict[str, str] = {}
        matches: list[str] = []

        while True:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            payload = response.json()
            matches.extend(
                ws["id"]
                for ws in payload.get("value", [])
                if ws.get("displayName", "").casefold() == workspace_name.casefold()
            )
            continuation_token = payload.get("continuationToken")
            if not continuation_token:
                break
            params = {"continuationToken": continuation_token}

        if not matches:
            raise RuntimeError(f"Workspace '{workspace_name}' not found or not accessible.")
        if len(matches) > 1:
            raise RuntimeError(f"Multiple workspaces named '{workspace_name}' found.")
        return matches[0]

    def get_table_url_root(self):
        ws_id = self._get_default_workspace_id()
        lh_id = self._get_default_lakehouse_id(ws_id)
        raise NotImplementedError(
            f"abfss://{ws_id}@onelake.dfs.fabric.microsoft.com/{lh_id}/Tables/dbo/account"
        )
