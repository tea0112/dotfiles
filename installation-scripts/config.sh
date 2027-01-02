#!/bin/bash

echo ".------------------------------------------------."
echo "|                  Config Zsh                    |"
echo "'------------------------------------------------'"
# ZSH_CUSTOM=~/.oh-my-zsh/custom
rm -rf ~/.zshrc
rm -rf ~/.zprofile
rm -rf ~/.inputrc
cp ~/dotfiles/.zshrc ~
cp ~/dotfiles/.zprofile ~
cp ~/dotfiles/.inputrc ~

echo ".------------------------------------------------."
echo "|                     tmuxp                      |"
echo "'------------------------------------------------'"
rm -rf ~/.config/tmuxp
cp -r ~/dotfiles/.config/tmuxp ~/.config

echo ".------------------------------------------------."
echo "|                     vim                        |"
echo "'------------------------------------------------'"
rm -rf ~/.vimrc
cp ~/dotfiles/.vimrc ~

echo ".------------------------------------------------."
echo "|                     clangd                     |"
echo "'------------------------------------------------'"
rm -rf ~/.config/clangd
cp -r ~/dotfiles/.config/clangd ~/.config

echo ".------------------------------------------------."
echo "|                     ranger                     |"
echo "'------------------------------------------------'"
# rm -rf ~/.config/ranger
# cp -r ~/dotfiles/.config/ranger ~/.config

echo ".------------------------------------------------."
echo "|                   Config Mpv                   |"
echo "'------------------------------------------------'"
rm -rf ~/.config/mpv
cp -r ~/dotfiles/.config/mpv ~/.config

echo ".------------------------------------------------."
echo "|                    Config i3                   |"
echo "'------------------------------------------------'"
# rofimoji
# arandr
# gnome-disk-utility
# wmctrl
# xdotool
# lxqt-policykit
# network-manager-applet
# blueman
# autorandr
# feh
# xfce4-notifyd
# ttf-font-awesome
rm -rf ~/.config/i3
cp -r ~/dotfiles/.config/i3 ~/.config

echo ".------------------------------------------------."
echo "|                  Config Rofi                   |"
echo "'------------------------------------------------'"
rm -rf ~/.config/rofi
cp -r ~/dotfiles/.config/rofi ~/.config

echo ".------------------------------------------------."
echo "|               Config Polybar                   |"
echo "'------------------------------------------------'"
rm -rf ~/.config/polybar
cp -r ~/dotfiles/.config/polybar ~/.config

echo ".------------------------------------------------."
echo "|               Config Starship                  |"
echo "'------------------------------------------------'"
rm -rf ~/.config/starship.toml
cp ~/dotfiles/.config/starship.toml ~/.config

echo ".------------------------------------------------."
echo "|                  mimetype                      |"
echo "'------------------------------------------------'"
# rm -rf ~/.config/mimeapps.list
# cp ~/dotfiles/.config/mimeapps.list ~/.config

echo ".------------------------------------------------."
echo "|                  Zathura                       |"
echo "'------------------------------------------------'"
rm -rf ~/.config/zathura
cp -r ~/dotfiles/.config/zathura ~/.config

echo ".------------------------------------------------."
echo "|                  Config Neovim                 |"
echo "'------------------------------------------------'"
rm -rf ~/.config/nvim
cp -r ~/dotfiles/.config/nvim ~/.config
cp ~/dotfiles/.shellcheckrc ~
cp ~/dotfiles/.ideavimrc ~

echo ".------------------------------------------------."
echo "|                   Config nnn                   |"
echo "'------------------------------------------------'"
# rm -rf ~/.config/nnn
# cp -r ~/dotfiles/.config/nnn ~/.config

echo ".------------------------------------------------."
echo "|                   Config Picom                 |"
echo "'------------------------------------------------'"
rm -rf ~/.config/picom
cp -r ~/dotfiles/.config/picom ~/.config

echo ".------------------------------------------------."
echo "|                 Config tmux                    |"
echo "'------------------------------------------------'"
rm -rf ~/.tmux.conf
cp ~/dotfiles/.tmux.conf ~

echo ".------------------------------------------------."
echo "|               Configure Alacritty              |"
echo "'------------------------------------------------'"
rm -rf ~/.config/alacritty
cp -r ~/dotfiles/.config/alacritty ~/.config

echo ".------------------------------------------------."
echo "|               Configure WezTerm                |"
echo "'------------------------------------------------'"
rm -rf ~/.config/wezterm
cp -r ~/dotfiles/.config/wezterm ~/.config

echo ".------------------------------------------------."
echo "|                 Config go tools                |"
echo "'------------------------------------------------'"
rm -rf ~/go-tools
cp -r ~/dotfiles/go-tools ~

echo ".------------------------------------------------."
echo "|                Config Opencode                 |"
echo "'------------------------------------------------'"
# Symlink instead of copy. opencode2 writes its own runtime files into this
# directory (service.json, cli.json), so the directory itself cannot be
# replaced wholesale — and copying the config out of dotfiles is what let the
# two versions drift apart in the first place.
mkdir -p ~/.config/opencode
rm -rf ~/.config/opencode/opencode.jsonc
rm -rf ~/.config/opencode/AGENTS.md
rm -rf ~/.config/opencode/skills
ln -s ~/dotfiles/.config/opencode/opencode.jsonc ~/.config/opencode/opencode.jsonc
ln -s ~/dotfiles/.config/opencode/AGENTS.md ~/.config/opencode/AGENTS.md
ln -s ~/dotfiles/.config/opencode/skills ~/.config/opencode/skills

echo ".------------------------------------------------."
echo "|                  Config omp                     |"
echo "'------------------------------------------------'"
# omp managed-skills are synced per-skill: content lives in
# ~/dotfiles/.agents/skills, the runtime dir holds symlinks.
# Add one ln -sfn line per synced skill.
mkdir -p ~/.omp/agent/managed-skills
ln -sfn ~/dotfiles/.agents/skills/searching-with-agy ~/.omp/agent/managed-skills/searching-with-agy
ln -sfn ~/dotfiles/.agents/skills/syncing-skills-to-dotfiles ~/.omp/agent/managed-skills/syncing-skills-to-dotfiles
ln -sfn ~/dotfiles/.agents/skills/omp-orchestrate-vibe-setup ~/.omp/agent/managed-skills/omp-orchestrate-vibe-setup
ln -sfn ~/dotfiles/.agents/skills/omp-global-agent-rules ~/.omp/agent/managed-skills/omp-global-agent-rules
ln -sfn ~/dotfiles/.agents/skills/agent-sync ~/.omp/agent/managed-skills/agent-sync
ln -sfn ~/dotfiles/.agents/skills/converting-pdf-to-markdown ~/.omp/agent/managed-skills/converting-pdf-to-markdown
ln -sfn ~/dotfiles/.agents/skills/ielts-note-to-anki-apkg ~/.omp/agent/managed-skills/ielts-note-to-anki-apkg
ln -sfn ~/dotfiles/.agents/skills/movie-dialogue-decoder ~/.omp/agent/managed-skills/movie-dialogue-decoder
ln -sfn ~/dotfiles/.agents/skills/reverse-engineer-anything ~/.omp/agent/managed-skills/reverse-engineer-anything
# omp global agent rules: content lives in dotfiles, runtime file is a symlink.
mkdir -p ~/.omp/agent
rm -rf ~/.omp/agent/AGENTS.md
ln -s ~/dotfiles/.omp/agent/AGENTS.md ~/.omp/agent/AGENTS.md
ln -sfn ~/dotfiles/.agents/skills/explain ~/.omp/agent/managed-skills/explain
mkdir -p ~/.omp/agent/prompts
ln -sfn ~/dotfiles/.omp/agent/prompts/explain.md ~/.omp/agent/prompts/explain.md

echo ".------------------------------------------------."
echo "|              Global agent skills                |"
echo "'------------------------------------------------'"
# Cross-runtime skills dir (~/.agents/skills — read by Codex, Copilot CLI,
# Gemini CLI). Whole-dir symlink; ALL skill content lives in
# ~/dotfiles/.agents/skills. omp managed-skills link per-skill into it.
rm -rf ~/.agents/skills
ln -s ~/dotfiles/.agents/skills ~/.agents/skills

echo ".------------------------------------------------."
echo "|              Config hermes                      |"
echo "'------------------------------------------------'"
# hermes agent skills live in ~/.hermes/skills; link per-skill from
# the shared content home.
mkdir -p ~/.hermes/skills
ln -sfn ~/dotfiles/.agents/skills/searching-with-agy ~/.hermes/skills/searching-with-agy
