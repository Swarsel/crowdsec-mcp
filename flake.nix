{
  description = "CrowdSec MCP";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.05";
    systems.url = "github:nix-systems/default";
    treefmt-nix = {
      url = "github:numtide/treefmt-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    git-hooks = {
      url = "github:cachix/git-hooks.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      systems,
      treefmt-nix,
      git-hooks,
      ...
    }:
    let
      inherit (nixpkgs) lib;
      eachSystem = lib.genAttrs (import systems);
      pkgsFor = eachSystem (system: nixpkgs.legacyPackages.${system});

      treefmtFor = eachSystem (
        system:
        treefmt-nix.lib.evalModule pkgsFor.${system} {
          projectRootFile = "flake.nix";
          programs = {
            nixfmt.enable = true;
            deadnix.enable = true;
            statix.enable = true;
            ruff-check.enable = true;
            ruff-format.enable = true;
          };
        }
      );

      preCommitFor = eachSystem (
        system:
        git-hooks.lib.${system}.run {
          src = ./.;
          hooks = {
            treefmt = {
              enable = true;
              package = treefmtFor.${system}.config.build.wrapper;
            };
            deadnix.enable = true;
            statix.enable = true;
            ruff.enable = true;
            ruff-format.enable = true;
            check-merge-conflicts.enable = true;
            detect-private-keys.enable = true;
            end-of-file-fixer.enable = true;
            trim-trailing-whitespace.enable = true;
          };
        }
      );
    in
    {
      overlays.default = final: _prev: {
        crowdsec-mcp = final.callPackage ./package.nix { };
      };

      packages = eachSystem (system: {
        crowdsec-mcp = pkgsFor.${system}.callPackage ./package.nix { };
        default = self.packages.${system}.crowdsec-mcp;
      });

      formatter = eachSystem (system: treefmtFor.${system}.config.build.wrapper);

      checks = eachSystem (system: {
        formatting = treefmtFor.${system}.config.build.check self;
        pre-commit = preCommitFor.${system};
      });

      devShells = eachSystem (
        system:
        let
          pkgs = pkgsFor.${system};
        in
        {
          default = pkgs.mkShell {
            inputsFrom = [ self.packages.${system}.crowdsec-mcp ];
            packages = [
              (pkgs.python3.withPackages (ps: [
                ps.fastmcp
                ps.httpx
              ]))
              pkgs.ruff
            ];
            inherit (preCommitFor.${system}) shellHook;
          };
        }
      );
    };
}
