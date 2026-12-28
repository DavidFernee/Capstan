#!/usr/bin/perl
# Runs what tests/mac/bundle.py planned for actors and the network on a real Mac, which has perl but no Python. The
# peers are those of tests/net/ (tcp_client.py, udp_client.py, sealed.py and actors.py), on this machine only.
#
#   threads_and_network.pl [TIMES]      what several workers do is run TIMES times (1)
#
# Prints each run that did not end as it must, then one line; exits with 0 if there was none.
use strict;
use warnings;
use File::Find ();
use File::Temp ();
use IO::Select;
use IO::Socket::IP;
use JSON::PP ();
use POSIX ();
use Socket qw(SOCK_DGRAM SOCK_STREAM SOL_SOCKET SO_RCVBUF SHUT_RDWR);
use Time::HiRes qw(sleep);

my $times = shift // 1;
my $jobs = 4;                                   # programs at once, each with up to 16 threads
my $pause = 0.01;

sub contents { my ($path) = @_; open my $f, '<:raw', $path or die "$path: $!\n"; local $/; return <$f> // ''; }

sub made {
    my ($type, $six, @more) = @_;
    return IO::Socket::IP->new(LocalHost => $six ? '::1' : '127.0.0.1', LocalPort => 0, Type => $type, @more);
}

# One connection, as Peer.serve() has it. The process ends with its peer.
sub serve {
    my ($c, $what) = @_;
    my $got = '';
    if ($what eq 'echo') {
        while (length $got < 4) { sysread $c, $got, 16, length $got or return; }
        syswrite $c, 'pong' if $got eq 'ping';
    } elsif ($what eq 'slow') {
        while (syswrite $c, 'x') { sleep 0.1; }
    } elsif ($what eq 'oversized') {
        syswrite $c, 'y' x 1000;
    } elsif ($what eq 'close') {
        syswrite $c, 'bye';
        shutdown $c, SHUT_RDWR;
        return;
    } elsif ($what eq 'big') {
        my $want = join(',', 0 .. 149999) x 7;
        sleep 0.2;
        while (length $got < length $want) { sysread $c, $got, 1 << 18, length $got or return; sleep 0.002; }
        syswrite $c, $got eq $want ? 'pong' : 'ping';
    }
    sleep 30;                                   # hold it open
}

sub datagrams {
    my ($s, $what) = @_;
    while (defined(my $from = recv $s, my $data, 65536, 0)) {
        if ($what eq 'echo') { send $s, 'pong', 0, $from if $data eq 'ping'; }
        if ($what eq 'dropped') { send $s, $_, 0, $from for 'z' x 100, '', 'ok'; }
        if ($what eq 'budget') { send $s, $data, 0, $from; }
    }
}

# The relay of tests/net/sealed.py, which forges, shortens, turns back and repeats.
sub relay {
    my ($sa, $sb) = @_;
    my ($to_a, $to_b, $started, @a, @b);
    my $both = IO::Select->new($sa, $sb);
    while (my @ready = $both->can_read) {
        for my $s (@ready) {
            my $from = recv $s, my $data, 65536, 0;
            if ($s == $sa) {
                $to_a = $from;
                push @a, $data;
                if ($started) { send $sb, $data, 0, $to_b for 1 .. (@a == 2 ? 2 : 1); }
            } else {
                $to_b = $from;
                push @b, $data;
                send $sa, $data, 0, $to_a if $started;
            }
        }
        if (!$started && @a && @b) {
            $started = 1;
            my $first = $a[0];
            my ($version, $flags, $bit) = ($first) x 3;
            substr($version, 0, 1) = "\x02";
            substr($flags, 1, 1) = "\x01";
            substr($bit, -1, 1) ^= "\x01";
            send $sb, $_, 0, $to_b for 'junk', $version, $flags, $bit, $first;
            send $sa, $_, 0, $to_a for $first, $b[0];
        }
    }
}

# Starts a peer in a process group of its own. Gives that and its ports.
sub peer {
    my ($kind, $what, $six) = @_;
    my @s = map { made($kind eq 'tcp' ? SOCK_STREAM : SOCK_DGRAM, $six) // die "no socket for a peer: $@\n" } 1 .. ($kind eq 'relay' ? 2 : 1);
    my @ports = map { $_->sockport } @s;
    return (0, @ports) if $what eq 'refused';
    if ($kind eq 'tcp') {
        setsockopt $s[0], SOL_SOCKET, SO_RCVBUF, pack('i', 4096) if $what eq 'noread';
        listen $s[0], 16 or die "listen: $!\n";
    }
    my $pid = fork // die "fork: $!\n";
    if (!$pid) {
        setpgrp 0, 0;
        $SIG{PIPE} = 'IGNORE';
        if ($kind eq 'relay') { relay(@s); }
        if ($kind eq 'udp') { datagrams($s[0], $what); }
        my @held;
        while ($kind eq 'tcp' && (my $c = $s[0]->accept)) {
            my $child = fork // POSIX::_exit(1);
            if (!$child) { serve($c, $what); POSIX::_exit(0); }
            close $c;
        }
        POSIX::_exit(0);
    }
    setpgrp $pid, $pid;                         # whichever of the two is first
    return ($pid, @ports);
}

# Runs one of the plan. Gives what is wrong with how it ended, or nothing.
sub run_one {
    my ($run, $here) = @_;
    my $place = File::Temp->newdir('run-XXXXXX', DIR => "$here/out");
    my ($group, @ports) = $run->{peer} ? peer(@{$run->{peer}}) : (0);
    my $host = $run->{six} ? '[::1]' : '127.0.0.1';
    my @args = (@{$run->{args}}, map { "$host:$_" } @ports);
    pipe my $end, my $into or die "pipe: $!\n";
    my $pid = fork // die "fork: $!\n";
    if (!$pid) {
        close $into if ref $run->{input};       # otherwise it stays open and empty
        open STDIN, '<&', $end;
        open STDOUT, '>', "$place.said";
        open STDERR, '>&', \*STDOUT;
        chdir $place;
        $ENV{$_} = $run->{env}{$_} for keys %{$run->{env}};
        alarm $run->{limit};
        exec { "$here/$run->{file}" } $run->{file}, @args or POSIX::_exit(126);
    }
    close $end;
    if (ref $run->{input}) {
        local $SIG{PIPE} = 'IGNORE';
        $into->autoflush(1);
        for my $part (@{$run->{input}}) { print {$into} $part; sleep $pause; }
        close $into;
    }
    waitpid $pid, 0;
    my $status = $? & 127 ? -($? & 127) : $? >> 8;
    if ($group) { kill 'KILL', -$group; waitpid $group, 0; }
    my $said = contents("$place.said");
    unlink "$place.said";
    my @left;
    File::Find::find({ no_chdir => 1, wanted => sub { push @left, substr $_, length("$place") + 1 if -f $_ } }, "$place");
    my $left = join ' ', sort @left;
    my $end_of = length $said > 1500 ? '...' . substr $said, -1500 : $said;
    if ($run->{any}) { return $status >= 0 && $status < 100 && $said !~ /check failed/ ? '' : "status $status\n$end_of"; }
    if ($run->{same}) {
        my $want = contents("$here/$run->{same}");
        return '' if $status == $run->{status} && $said eq $want && $left eq $run->{leaves};
        my ($i, @ours) = (0, split /\n/, $said);
        for my $line (split /\n/, $want) { last if ($ours[$i] // '') ne $line; $i += 1; }
        return "status $status, not $run->{status}, and leaves '$left'; it differs from x86-64 at line " . ($i + 1) . ': ' . ($ours[$i] // 'nothing') . "\n";
    }
    return '' if $status == $run->{status} && index($said, $run->{has}) >= 0 && $left eq $run->{leaves} && (() = $said =~ /check failed/g) <= 1;
    return "status $status, not $run->{status}, and leaves '$left'\n$end_of";
}

my $here = POSIX::getcwd();
$ENV{CAPSTAN_TEST_TOKEN} = 'open sesame';
mkdir 'out';
my @plan = @{JSON::PP->new->utf8->decode(contents('plan.json'))};
my $six = made(SOCK_DGRAM, 1);
my $without = $six ? 0 : grep { $_->{six} } @plan;
@plan = grep { $six || !$_->{six} } @plan;
my @todo = map { my $run = $_; ($run) x ($run->{again} ? $times : 1) } @plan;

# Each of a few processes takes every so many-th run.
my @found;
for my $me (0 .. $jobs - 1) {
    my $pid = open my $from, '-|';
    die "fork: $!\n" if !defined $pid;
    if (!$pid) {
        my ($n, $bad) = (0, 0);
        for (my $i = $me; $i < @todo; $i += $jobs) {
            my $run = $todo[$i];
            my $wrong = run_one($run, $here);
            $n += 1;
            if ($wrong) {
                $bad += 1;
                print "FAIL $run->{file} @{$run->{args}} ", join(' ', map { "$_=$run->{env}{$_}" } sort keys %{$run->{env}}), ": $wrong\n" if $bad <= 10;
            }
        }
        print "ran $n $bad\n";
        close STDOUT;
        POSIX::_exit(0);
    }
    push @found, $from;
}
my ($ran, $bad) = (0, 0);
for my $from (@found) {
    while (my $line = <$from>) {
        if ($line =~ /^ran (\d+) (\d+)$/) { $ran += $1; $bad += $2; } else { print $line; }
    }
}
$bad += 1 if $ran != @todo;
print "$ran of ", scalar @todo, " runs, $bad wrong", $without ? "; no IPv6 here, so $without were left out" : '', "\n";
exit($bad > 0);
