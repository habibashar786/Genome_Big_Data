"""Run additional probes in the existing isolated security rehearsal."""
import scripts.review_context_security_20261026 as review

review.OUT=review.ROOT/'.tools/context-keyboard-deploy-security-20261026'
review.PROJECT='genomeflow-context-keyboard-security-20261026'
review.FRONTEND_IMAGE='genomeflow-context-frontend:security-a11y-20261026'
original=review.compose


def checked(label,*args):
    result=original(label,*args)
    if label=='fixtures':
        original('negative-boundaries','run','--rm','--no-deps','--entrypoint','python',
                 'runner','/app/scripts/check_context_local_security.py')
    return result


review.compose=checked
if __name__=='__main__': review.main()
