# Isolated VM network configuration

The static address in the coursework design (`192.168.56.10/24`) is for a dedicated Ubuntu Server VM attached to a host-only adapter. It must not be assigned to this WSL2 host: WSL manages the dynamic `172.20.0.0/20` interface and default route.

On the disposable Ubuntu VM only:

1. Inspect interfaces with `ip -brief link` and `ip -brief address`.
2. Identify the host-only NIC from the VM settings; replace `REPLACE_WITH_HOST_ONLY_INTERFACE` in `90-agriconnect-host-only.yaml.example` with its real name.
3. Keep the existing NAT/default-route interface unchanged. This host-only template deliberately sets no default route.
4. Review the rendered file, copy it into `/etc/netplan/`, then use `sudo netplan try` from the VM console before `sudo netplan apply`.
5. Set the hostname only on that VM with `sudo hostnamectl set-hostname agriconnect-node1`, then log in again and verify `hostnamectl`.
6. Confirm the admin VM is `192.168.56.20/24`; test `ping -c 3 192.168.56.20` and `nc -vz 192.168.56.20 22` only when the peer is online and the relevant service is expected.

Do not use the example as-is, overwrite the host's network configuration, or run `netplan apply` over an SSH session without an out-of-band recovery path.
