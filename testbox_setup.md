To finish staging, run this on testbox once it's reachable. On your laptop, get a registration token first (it expires after one hour):

    gh api -X POST repos/ejorr53040/cat-GPT-research/actions/runners/registration-token --jq .token

Then on testbox:

    mkdir ~/actions-runner && cd ~/actions-runner
    v=$(curl -s https://api.github.com/repos/actions/runner/releases/latest | jq -r .tag_name | tr -d v)
    curl -sL https://github.com/actions/runner/releases/download/v$v/actions-runner-linux-x64-$v.tar.gz | tar xz
    ./config.sh --url https://github.com/ejorr53040/cat-GPT-research --token <TOKEN> --labels testbox --name testbox --unattended
    sudo ./svc.sh install ejorr && sudo ./svc.sh start

The first staging run is waiting for this runner. GitHub cancels it after 24 hours; if that happens, start it again from the Actions tab.
