{
  lib,
  python3,
}:
python3.pkgs.buildPythonApplication {
  pname = "crowdsec-mcp";
  version = "0.1.0";
  pyproject = true;

  src = ./.;

  build-system = [ python3.pkgs.setuptools ];

  dependencies = with python3.pkgs; [
    fastmcp
    httpx
  ];

  pythonImportsCheck = [ "crowdsec_mcp" ];

  meta = {
    description = "Read-only MCP server for CrowdSec LAPI decisions and alerts";
    homepage = "https://github.com/vbc-it/crowdsec-mcp";
    license = lib.licenses.mit;
    mainProgram = "crowdsec-mcp";
  };
}
