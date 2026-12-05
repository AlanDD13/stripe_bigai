# Stripe Big AI Hackathon

Use [Idea discussion](https://github.com/AlanDD13/stripe_bigai/issues/1) to choose the project and the [Team Message Board](https://github.com/AlanDD13/stripe_bigai/issues/2) to coordinate implementation.

At kickoff, agree on the demo, name an integrator, and record who owns each area in [AGENTS.md](AGENTS.md). Use one short-lived branch per task and open a pull request against `main`.

The board works in GitHub or from a terminal with [GitHub CLI](https://cli.github.com/) authenticated as your own account.

```sh
gh auth login --hostname github.com
./tools/board whoami
./tools/board read
./tools/board post "[Your name / agent] Ready for review. PR #N. Checks: ..."
```

GitHub issues and pull requests in this repo are public. Use Stripe test mode for development and keep keys, webhook signing secrets, and real customer or payment data out of commits, comments and screenshots.
