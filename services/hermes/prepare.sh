# Prepares the volume of Hermes, as root, before it starts (k8s/hermes/app/hermes.yaml).
if [ ! -e /opt/data/config.yaml ]; then
  install -m 600 -o hermes -g hermes /config/config.yaml /opt/data/config.yaml
  # Hermes does not add its own skills: config.yaml lists the ones to use.
  touch /opt/data/.no-bundled-skills
  chown hermes:hermes /opt/data/.no-bundled-skills
fi
# The browsers of the previous container cannot remove their lock, and the next ones would not start.
rm -f /opt/data/bot-desktop/browser-profile/Singleton* /opt/data/profiles/*/bot-desktop/browser-profile/Singleton*
# The plugin for live calls, always the version of this repository.
plugin=/opt/data/plugins/realtime
install -d -o hermes -g hermes /opt/data/plugins "$plugin"
install -m 644 -o hermes -g hermes /realtime/plugin.yaml /realtime/__init__.py "$plugin"
chown hermes:hermes /opt/data
chmod 700 /opt/data
# Other profiles (bots) do not see the variables of the container, only this file, which all of them read.
printf '%s\n' "OPENAI_ENDPOINT_API_KEY=$OPENAI_ENDPOINT_API_KEY" "LOCAL_SERVICES_KEY=$LOCAL_SERVICES_KEY" >/shared-keys/.env
chown hermes:hermes /shared-keys/.env
chmod 400 /shared-keys/.env
