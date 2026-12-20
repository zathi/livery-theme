{
  description = "livery themes for apps, built on livery";

  outputs = { self }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
    in
    {
      homeModules.livery = import ./nix/home.nix { livery = self; };
      homeModules.default = self.homeModules.livery;
      # older name, kept for home-manager setups that still use it
      homeManagerModules = self.homeModules;
    };
}
