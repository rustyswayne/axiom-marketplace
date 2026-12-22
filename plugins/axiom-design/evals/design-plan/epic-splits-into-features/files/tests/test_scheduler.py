from app.jobs import scheduler


def test_nightly_registers_a_job():
    @scheduler.nightly(2)
    def job():
        pass

    assert scheduler.JOBS['job'][0] == 2
